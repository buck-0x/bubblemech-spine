# Cross-repository parents

Read when a to-spec parent has, or is about to have, a ticket that lands in another repository: before `to-tickets` creates such a ticket, at Start work on an issue whose `Lands in:` line or parent names another repository, when a PR is composed under such a parent, when a member session reads the spec or records a deviation, in orientation's tie test, and at retirement. The terms lead repository, member repository, and cross-repository parent are those of `docs/specs/2026-12-05-cross-repo-parents-and-home-sweep-design.md`. Every path and command here is run against the target (`references/target-repo.md`); a read or a write in another repository names it with `git -C` or `gh -R`, never with a `cd`.

## The lead repository and its parent

- **The lead is wherever `to-spec` runs.** The lead repository is the one whose `docs/specs/` holds the spec. No contract line, label, or file names it; the plugin never picks a lead and never moves a spec between repositories. Your human partner picks it when starting the spec. The rule of thumb: the furthest-upstream repository that changes (the protocol repository for a protocol change), otherwise the repository where acceptance is shown.
- **The parent is the lead's ordinary to-spec parent.** It is created by the lead's rules under "Where issues live" and identified by its `Spec:` permalink. Nothing stored on it marks it as cross-repository: it is a cross-repository parent when at least one sub-issue's `Lands in:` line, in either form, names a repository other than the lead. A member repository is a repository, other than the lead, that one of its tickets lands in. The plugin creates no parent in an umbrella or program project.
- **Completion scope is the lead's.** The lead's "Completion scope at publishing" rule decides whether the parent is release scope. A spec that promises the whole system working, in a lead with release tracking on, gives a release-scope parent that closes only through the lead's closure route with acceptance evidence; otherwise the parent is implementation scope.

## The `Lands in:` line

The line is `Lands in: https://<host>/<owner>/<name>`, on a line of its own in the issue's description.

- **Who carries it.** A ticket that lands in a repository other than the lead always carries it, whichever run creates it and wherever that run's session sits: the test is the ticket's repository against the one its parent's `Spec:` permalink names, not how many repositories one run creates for. The lead's own tickets carry it from then on: every ticket created by a run that also creates one for another repository, or under a parent that already has one.
- **Earlier tickets are not rewritten.** A ticket of a to-spec parent that has no line lands in the lead: its parent's permalink ties it there. The run that creates the spec's first ticket for another repository lists the earlier tickets in its report.
- **The step that creates the ticket writes the line.** The plugin never rewrites it on an inference. A person changes it when the work moves, and changing the line is half of the move: the ticket also goes to the new repository's team and project and takes its labels ("Placing a ticket").
- **Compared as a `Spec:` permalink is:** by owner and name, without regard to case. The host is written and not compared: the permalink test, the status Action's pattern, and the tie test's PR URL all fix it at `github.com`. When the names differ only because a repository was renamed, transferred, or cloned from a fork, ask.
- **Unreadable lines.** Two such lines on one issue, or a line that does not parse, read as no line. Orientation queues `lands-in line unreadable: <ID>` for one it meets.
- **The awaiting-placement form** is `Lands in: https://<host>/<owner>/<name> (awaiting placement)`; it is the one suffix read. The fallback of "Creating a ticket for a member" writes it on a ticket it had to create in the lead. It says where the ticket should go and ties it to nothing: the ticket is tied by today's tests, which give the lead, until a person places it and removes the suffix. It still counts as naming that repository when deciding whether a parent is cross-repository.
- The line goes only on a ticket of a to-spec parent. No per-issue label or custom field carries the repository.

## Creating a ticket for a member

A ticket is created by the rules of the repository it lands in. Its target is that repository (`references/target-repo.md`): the member's contract supplies the team id, the project, the labels, and the access restriction, and the ticket is a sub-issue of the lead's parent.

- **Project:** the one the member's children rule gives (`references/folder-projects.md`, "Where a new item is created"): the parent's project when that is also one of the member's own projects, otherwise the member's home project. The approved spec or plan may name another of that repository's projects for one ticket.
- **Team:** the member's. Linear allows a sub-issue on a different team from its parent.
- **The member's spine first.** When a member has `docs/agents/spine.md`, the session walks those tickets' scope against that spine's `C` and `A` statements before it creates any of the spec's tickets; a contradiction stops for your human partner. A member that cannot be read is not checked, and the report says so. Nothing amends a member's spine at ticket creation: a new project-level fact for the member reaches its spine through that repository's own amendment events (the retirement of a plan it wrote for its ticket, or your human partner's request).
- **One ticket, one repository.** Under a cross-repository parent a ticket never spans repositories. Work that changes two repositories is one ticket per repository, joined by `blocks` when the order matters.

**Five causes, one fallback.** The session resolves the member to exactly one path under the naming rule of `references/target-repo.md`, reads its contract, and creates the ticket there. Five causes stop that create:

1. **no path:** the name resolves to no path, or to more than one;
2. **no contract** at that path;
3. a contract naming **another tracker**;
4. **Ids Linear does not return:** the member's contract reads, and Linear does not return its team id or its project id to this session (a private team the session is not in, a stale id, or another workspace). The id rule of `references/target-repo.md` still governs the member as a target: no Linear write there, and both of its next steps in the report. No local fallback file is written for this ticket: a file under the member's `.scratch/` holds no parent, so the parent could move, and the spec retire, without that part;
5. a parent Linear refuses: the member reads and its ids come back, and Linear **refuses the ticket as a sub-issue** of the lead's parent on the member's team. A ticket is never created in the member without its parent: a ticket with no parent is no sub-issue, does not make the parent cross-repository, and leaves the parent free to move without that part.

For each, the session says so and asks. With nobody to answer, it creates the ticket in the lead's home project under the parent, by the lead's rules, with its line in the awaiting-placement form, and its report names the cause and carries both lines:

- `SYNC-TODO: place <ID> in <repository>`
- `SYNC-TODO: check the app grants and Also merged on this team in <lead> and <repository> when placing <ID>`

The second line is there because the fallback session has not read the member, so it can make neither the app-grant report nor the status report a creating session makes; placement owes both, in both directions ("Placing a ticket"). Orientation lists the ticket as `ticket awaiting placement: <ID>` in the lead, whatever the project's shared mark, and in the member once the ticket sits in one of the member's projects with the suffix still on. Tracking is not dropped, and nothing is created under guessed settings in another repository's project.

- **A cause that cannot clear.** Where the fourth cause proves to be another workspace, or Linear refuses that parent for the member's team whoever sets it, the ticket can never be placed under this parent. It stays the lead's, as one for a repository with no Linear contract does.
- **A repository with no Linear contract cannot take the ticket.** Placement needs a member contract, so where the repository has none, or its contract names another tracker, there is nothing to place into until setup runs there. The ticket stays the lead's in the awaiting-placement form and holds the parent, which is the truth: that part of the spec is tracked nowhere else. A person ends it one of three ways: sets that repository up and places the ticket; closes it by hand once the work is done, as a person closes any issue whose work the plugin did not track; or cancels it.

## Order across repositories

- **`blocks` across repositories.** The provider's ticket blocks the consumer's, across projects and teams; Linear accepts a `blocks` relation across teams, and a sub-issue on another team than its parent. If Linear refuses a relation all the same, the ticket is still created and the report carries `SYNC-TODO: add blocks <blocker ID> -> <blocked ID>`. If it refuses the parent, that is the fifth cause above: no ticket is created in the member.
- **"Merged" is read from Linear.** A blocker in another repository clears by the contract's existing reading: a completed state, a non-final status on this path, or a status listed under "Also merged on this team". That line also takes the non-final path statuses of repositories on another team whose issues block, or are sub-issues of, this repository's. A sub-team that inherits its parent team's statuses needs no entry beyond what the parent team's repositories need. Statuses are matched by name, so two teams that use one name for different stages are read as the same step.
- **"Recognized" has one definition,** the status Action's `linear_merge_state`, read in this order:
    1. merged: a completed state;
    2. canceled: a canceled state;
    3. merged: a non-final path status, or a status on the `Also merged on this team` line, by name;
    4. not recognized: a mapped release stage, whatever its state type;
    5. open: a backlog, triage, or unstarted state, or this contract's In Progress, In Review, or Needs Human status by name;
    6. not recognized: anything else, which is any other started status, another team's own pre-merge status under another name (such as a `Code Review`) included.
- **A status that is not recognized** counts as not merged and is reported. It has two causes: a path status of the other repository's team that belongs on the line, or that team's own pre-merge status, which needs nothing and clears when the ticket moves on. A pre-merge status is never added to the line: it would read an unmerged ticket as merged. Orientation shows a blocker at such a status with `(status not recognized)` in its state cell, and an implementation-scope sub-issue of one of this repository's open to-spec parents at such a status as `status not recognized: <ID> (at <status>)`.
- **Who reports a status a line lacks.** The session that creates tickets has read each contract it creates by, so it reports each non-final path status that a line lacks: `SYNC-TODO: add <status> to Also merged on this team in <repository>`. It checks pairs by repository and not by team, because two repositories on one team can have different paths:
    - the lead's line, against the path of every other repository a sub-issue lands in;
    - for each `blocks` edge it creates between repositories, the line of the repository whose ticket is blocked, against the path of the blocker's repository. The lead's ticket blocking a member's is the common case, and there it is the member's line that lacks the status.

  A session that could not read one of the two contracts reports the statuses it knows and says which line it did not read. A person approves each contract edit ("Listing another repository's status").

## PR words and branches

- **A PR names its own ticket and nothing else.** Under a cross-repository parent every PR, in the lead and in each member, carries `Fixes <ticket ID>` by its own contract and no word for the parent: not `Part of`, and never `Fixes <parent ID>`. No branch name, PR title, or commit message carries the parent's identifier either; hierarchy alone links it. A member cannot know the lead's scope rules, `Part of` applies pre-merge statuses to a release-scope parent, and the last PR to merge can be in any repository, so no repository's PR can be trusted to close the parent.
- **No `Related to` for the parent either.** Where the contract's Closure route lets a PR reference a release-scope issue with `Related to <ID>` or not at all, under a cross-repository parent it is not at all, in the lead and in each member. `Related to` changes no status, and it attaches the PR to the parent: a member's PR on the lead's parent would tie that parent to the member by the tie test's PR rung.
- **The lead's last PR does not close the parent.** The contract's "Closing the parent" bullet has the last PR switch `Part of <parent-ID>` to `Fixes <parent-ID>`; under a cross-repository parent no PR does. The re-reads of the sibling sub-issues that bullet asks for show their lines.
- **An `implement-spec` integration branch carries only the feature slug** under a cross-repository parent, as it already does for a release-scope parent. A branch name links an issue with full automation, so a branch named for the parent would give the parent its pre-merge statuses through the integration PR, under either driver, and, under the `linear` driver, its merge status when that PR merges, while a member's ticket is open. Under the `action` driver the status Action lowers such a parent to its sub-issues' step and reports `parent ahead of sub-issues: <ID>`.
    - The session learns that a parent became cross-repository at the re-reads "Closing the parent" asks for: when it composes a PR, and again just before that PR merges.
    - A branch that carries the parent's identifier is renamed before its PR opens.
    - With the PR already open, the session says so and asks. Unattended, it leaves the branch and the PR as they are, goes on with its tickets, and reports `SYNC-TODO: unlink <parent ID> from PR <number> in <lead>`.
- **How the parent moves.** The lead's status Action follows a to-spec parent's sub-issues wherever they sit: it reads each implementation-scope sub-issue by identifier, with no project or team filter, and gives a parent with no PR of its own the lowest step any of them reached, canceled ones aside. A ticket with a PR in the lead counts at its evidenced step. A ticket that lands elsewhere counts by its Linear status: a status named like one of the lead's path statuses at that step, a completed state at the last step, and a status listed under "Also merged on this team" at the entry step. A ticket at any other status keeps the parent where it is, and the Action prints nothing for it; the lead's orientation names it. Without the Action, or before it runs, the existing hand rule applies: a session that finds a to-spec parent open with every sub-issue merged or canceled, at least one merged, sets the entry step's status.
- **Only a session whose target is the lead applies the hand rule.** In a member the parent is not a to-spec parent, and the contract's rule for a parent that is not a to-spec parent leaves out one whose `Spec:` permalink names another repository: a member session whose merge was the last re-reads the parent, names it and the lead in its report, and neither sets nor asks about its status. The same holds for a release-scope parent's first mapped stage: under a parent whose permalink names another repository the session records no stage and names the parent and the lead in its report. A session whose target is the lead records it, or the lead's status Action does.
- **The grant, in both directions.** A status Action's token reaches only the teams granted to its Linear app. A sub-issue the token cannot read is missing from the parent's list or skipped like one gone from Linear, so the parent can move, and the spec retire, while a member's ticket is open. A blocker the token cannot read is dropped, so a release-scope issue's Ready for Dev can be recorded with that blocker open. Neither is detected at run time, so the grant is a requirement:
    - the session that creates a ticket on a team other than the lead's reports `SYNC-TODO: grant the status Action's app in <repository> access to team <KEY>`, naming the lead and the ticket's team;
    - for each `blocks` edge it creates across teams, it reports the same line for the blocked repository and the blocker's team, where that repository runs the status Action;
    - a ticket that reaches another team by placement, not creation, gets the fallback's second line in its place.

  The guide's "Linear OAuth app" (`docs/guide.md`) gives the install step, and the audit's `App reach / status Action` row names each team (`references/settings-validation.md`).
- **A member's Action can follow the lead's parent.** When the lead's parent sits in a project that is also one of a member's own projects (its home project or a folder project) and both repositories are on one team, the member's status Action follows the parent too, once it is at a status named like one of the member's path statuses, and prints `spec in another repository: <ID>` on every run; in a project marked shared it does both only once the member has a PR for one of its tickets. A project on the member's `Also works issues from` line is not one of its own, and nothing happens there. Nothing needs fixing. Where the two contracts name different paths, the member's run can set a status the lead's path lacks, and the lead's run reports `path not advanced: <ID> (at <status>)` until the member's run completes the parent.

## Starting work

At Start work, before the claim, the lifecycle skill says so and asks in three cases:

1. the issue carries a `Lands in:` line that names a repository other than the target: it is the wrong issue, the wrong repository, or a stale line;
2. the line is in the awaiting-placement form, `(awaiting placement)`, in any repository: the ticket has not been placed;
3. the issue has no line and its parent's `Spec:` permalink names a repository other than the target.

- **The question for an issue with no line names three readings.** It is the lead's ticket: with no line it lands in the lead. It is this repository's ticket and lacks its line, which an unmigrated member's own `to-tickets` leaves. Or the session was asked to work the lead's ticket from this repository, which today's rules allow: an issue in another project of the team is in scope, and one issue may span repositories on one team (`references/target-repo.md`). On the third answer the claim proceeds by today's rules. It is offered only where the parent is not cross-repository: under a cross-repository parent a ticket never spans, and work that moved here is a line a person changes.
- **With nobody to answer,** the session reads the parent's other sub-issues. Under a cross-repository parent it leaves the issue, claims nothing, and names it in its report. Under a parent that is not cross-repository it works the issue as it does today and names the parent and its lead in its report, so a repository that takes no part in a cross-repository feature loses no unattended run to this check.
- **`implement-spec` works only the sub-issues that land in this repository.** Under a cross-repository parent in the lead it leaves a sub-issue whose line names another repository, in either form, without asking, and names it in its report. In a member, handed a parent whose permalink names another repository, it works the sub-issues whose line names this repository and leaves the rest the same way, those with no line included: the run cannot tell the lead's ticket from one of this repository's that lacks its line.

## Reading the spec from a member

A ticket links its parent in Linear, and the parent's `Spec:` permalink gives the approved text. For the Deviations recorded so far, read the spec at its path on the lead's entry branch:

1. from the lead's work tree when the session can reach it: `git -C <lead> fetch`, then `git -C <lead> show <remote>/<entry branch>:<spec path>`;
2. otherwise at the entry-branch URL on the host.

The entry branch is named only in the lead's contract: the first row of its `## Promotion path`, or its default branch when the contract has no such section. Read that contract in the lead's work tree, otherwise at the lead's default branch on the host. Where neither reads, read the spec at the lead's default branch and say the Deviations read may be behind the entry branch. Where the file is not on that branch, as when the lead's entry branch is not its default branch and the spec has not been promoted, work from the permalink's approved text and say no Deviations were read. A member never runs the spec-parent lookup for it: that lookup keeps permalinks naming the member, and finds nothing.

## Recording a deviation from a member

A deviation found in a member repository lands in the lead's spec file. The bullet is appended to `## Deviations` in the lead, as a commit that touches the spec file alone, landed the way the lead's publishing step lands a spec: pushed where the lead's entry branch accepts pushes, otherwise as a PR holding only the spec file, which the session waits to see merged.

- **That commit or PR names no issue:** no identifier in the branch name, the title, the body, or the commit message, and so no magic or relation word. The bullet it adds names the ticket, in the file. A PR of the lead that named the member's ticket would attach to it: the member's status Action would hold the ticket as spanning two repositories, and orientation would tie the ticket to the lead.
- **Recorded:** the ticket's completion comment gets `Deviation recorded in spec: <short name>` once the commit is on the lead's entry branch, and not before.
- **The lead cannot be written** (not reachable, no grant, or a refused write): the completion comment carries the whole bullet under `Deviation not yet in spec: <short name>`, and the report carries `SYNC-TODO: append deviation to <spec path> in <lead>`.
- **The PR has not merged when the session ends** (a required review, or nobody there to wait): the completion comment carries the whole bullet the same way, and the report carries `SYNC-TODO: merge deviation PR <number> in <lead>`. Nothing links that PR to the ticket, so the comment is what the lead's retirement finds.

Other repositories see the deviation as soon as it reaches the lead's entry branch, which is why the file is the first route and the comment the fallback.

## Whose issue it is

The orientation tie test of `references/folder-projects.md` ("Shared projects") reads the line before the parent's permalink:

- **The line ties first.** An issue with a readable `Lands in:` line is tied to the repository the line names, and its parent's `Spec:` permalink ties it to nothing. An issue without the line is tied as before.
- **Work here still ties.** A PR attachment of this repository and this repository's path record tie an issue whatever its line says, since they are evidence of work here; orientation then queues `lands in <repository>, worked here: <ID>`.
- **A project marked `no`.** An open issue in it whose line names another repository queues `shared line may be wrong: <project>`, and the audit warns. Two causes: another repository's work sits in a project that claims to have none (a member's ticket placed, correctly, in a project the lead and the member both own included, where the lead's shared line is what is wrong); or a ticket whose line was changed when its work moved and which was left in this project, where the ticket is what is wrong.
- **The awaiting-placement form** is left out of both, in a project with any shared mark. It ties the ticket to nothing, so the ticket is tied by today's tests, and its parent's permalink gives the lead. Orientation queues `ticket awaiting placement: <ID>` in two repositories, each for an issue in one of its own projects: the lead, and the repository the line names, once the half-placed ticket sits in one of its projects. A third repository that shares the project queues nothing.
- **Only this repository's projects are read.** An issue in no project of this repository is not read, whatever its line says: a member's ticket is created in the member's own project, so it is found there.
- The status Action does not read the line. A member's ticket moves by its own PR, as any issue does.

## Retirement across repositories

The lead retires the spec, on the existing trigger read across every ticket: the parent has merged, or reached Done for a release-scope parent, and each implementation-scope ticket has merged or been canceled, wherever it lands, by the reading of "Order across repositories". A ticket at a status the lead's contract does not recognize stops retirement and is named, as it stops a blocker from clearing.

1. **Deviations from comments.** The reconciliation step reads each member ticket's completion comment and appends any `Deviation not yet in spec:` bullet that the section lacks.
2. **Open PRs that change the spec file.** Before it deletes the spec file, it lists the lead's open PRs that change it: `gh pr list --state open --limit <n> --json number,title,files`, with the limit above the number of open PRs (the default reads 30). For each, it reads the bullets the PR adds under `## Deviations` (`gh pr diff <number>`) and appends any that the reconciled section lacks: a member session may still be waiting on that PR, with no comment written yet. It names each such PR in its report as superseded, with `SYNC-TODO: close deviation PR <number> in <lead>`, since merging it after the file is deleted would bring a retired spec back. An open PR that changes the file in any other way is named in the report and left alone. It closes none.
3. **Evidence for a member ticket is read where it is.** For a ticket that lands elsewhere, the PR is read in the repository its attachment URL names, `gh pr view <number> -R <owner>/<name>`, never by number in the lead. When that repository cannot be read, the completion comment's SHAs are listed unverified and the entry says so.
4. **The lead's spine pass leaves member tickets alone.** Their file lists are the member's paths, and a `SPINE-TODO:` line in a member ticket's completion comment is a remark about the member's spine. The pass re-verifies no `A` pointer against them and disposes of none of those lines; the report lists them per repository, for that repository's own amendment events.

A canceled member ticket is a Dropped candidate, as any canceled sub-issue is. The Document is created where the existing rule puts it, and the ledger row goes in the lead. A member repository retires nothing for the spec; a plan file a member wrote for its own ticket retires by that repository's rules. The trigger reads each ticket with the session's access: a ticket on a team the session cannot read may be missing from the parent's sub-issues altogether, and nothing detects that, so the people and the app that work a lead need every member team.

## Placing a ticket

Placing is a person's step; the plugin never moves an issue between teams or projects on its own inference. Linear gives a moved issue a new identifier on the destination team and keeps the old one resolving; it removes team labels, removes the project unless the project already has the destination team, keeps relations, and maps the status to the destination team's closest (Linear's documentation, "Move an issue to another team", read 2026-12-08; not run against a live workspace).

For a ticket awaiting placement:

1. Move the ticket to the member's team, when that is another team.
2. After the move, set the member's project (by the member's children rule) and the member's labels.
3. Read the ticket back to confirm the parent, and set it again where the move dropped it. Whether the parent link survives a move between teams was not run, so this check is never skipped.
4. Edit the line to remove the suffix, leaving `Lands in: https://<host>/<owner>/<name>`.
5. Make the checks placement owes, both ways, which the fallback session could not make because it had not read the member:
    - the lead's status Action app against the member's team, and the lead's `Also merged on this team` line against the member's path;
    - where a ticket of the lead blocks this one, the member's app against the lead's team, and the member's line against the lead's path.

   Each missing grant or status is handled as at creation: a grant by the install step in `docs/guide.md` ("Linear OAuth app"), a status by "Listing another repository's status".

The `<ID>` in the fallback's report lines is the identifier the ticket had before the move. Where a person skips step 5, a status missing from the member's line shows in the member's `## Waiting on` as `(status not recognized)`, one missing from the lead's line shows in the lead's orientation as `status not recognized: <ID> (at <status>)`, and a missing grant shows only as the audit's `UNVERIFIED` row.

For a ticket whose work moves to another repository: change its `Lands in:` line, then make steps 1 to 3 and step 5 for the new repository. A line changed on a ticket left where it sits shows as `shared line may be wrong: <project>` in a project marked `no`.

## Listing another repository's status

A status a creating session reports with `SYNC-TODO: add <status> to Also merged on this team in <repository>` is listed by a contract edit in that repository, on a PR like any contract change: a person applies it, or asks a session in that repository to. It is not a migration item: the status to add is known only from a creating session's report.

1. **The contract has a `## Promotion path` section:** add the name to the `Also merged on this team` line. A section that leaves the line out gains the line first.
2. **The contract has no `## Promotion path` section:** add the one-row section built as setup and migration's status Action item builds it (`references/migrate-retrofit.md`, "Status Action"), never from the template's literal defaults:
    - the default branch resolved from the remote (`git ls-remote --symref <remote> HEAD`);
    - the status cell holding the completed state the team uses;
    - a `Role statuses` line listing all four roles when "Triage labels" renames one;
    - the `Secret store` line when the status Action is installed with a store other than `repository`;
    - no `Status driver` line, which leaves the driver at `linear`.

   Then put the status on the `Also merged on this team` line.

The template's defaults name `Done` and the canonical role names, and once the section exists the status Action reads its cell: on a team whose completed state has another name, every run would fail on the missing status. A pre-merge status is never listed ("Order across repositories").

## The edit set's clauses

Migration's "cross-repository text" feature set (`references/contract-upgrade.md`) and the audit's `Cross-repository text / contract` row read this table. Migration reads the set's state from `diff`, block by block, and approves and writes the set as whole member blocks. The audit, not migration, finds the set by its opening words, `**Tickets that land in another repository.**`, which open the first of the bullets it adds to "Publishing tickets (to-tickets)". Each clause is one fixed phrase in the block the table names; the phrase appears there verbatim and nowhere else in the file that holds it.

- A member block whose section is not installed, and not approved in the same run, is left out, and the report carries `SYNC-TODO: cross-repository text incomplete (<section> not installed)`.
- A member block left in local wording is kept, since an approved set never overwrites it unless its own line is approved, and the report carries `SYNC-TODO: cross-repository text incomplete (<clause> not placed)` once for each fixed phrase the block lacks, naming the clause by that phrase.
- A declined set leaves `SYNC-TODO: cross-repository text not installed`.
- Clause 14 applies only where the contract has a `## Promotion path` section; elsewhere it is left out, reported nowhere, and not counted missing. Clause 20 applies only where the contract has a Spine section.

| # | Block | Needs installed | Fixed phrase |
|---|---|---|---|
| 1 | `Where issues live / Children follow their parent` | folder project text | except a ticket that lands in another repository, which takes the project that repository's rules give |
| 2 | `Publishing tickets (to-tickets) / "If the source is an existing Linear issue"` | `## Publishing tickets (to-tickets)` | a ticket that lands in another repository is still a sub-issue of this source and takes that repository's project |
| 3 | `Publishing tickets (to-tickets) / "If the source is an existing Linear issue"` | `## Publishing tickets (to-tickets)` and the to-spec binding | a source whose `Spec:` permalink names another repository |
| 4 | `Publishing tickets (to-tickets) / Spine walk before publishing` | the to-spec binding | walk those tickets' scope against that repository's spine |
| 5 | `Publishing specs (to-spec) / Finding and reading a spec parent` | the to-spec binding | read the spec on the lead's entry branch |
| 6 | `Publishing specs (to-spec) / Finding and reading a spec parent` | the to-spec binding | works only the sub-issues that land in this repository |
| 7 | `Working conventions (every session) / Status flow` | `## Working conventions (every session)` | under a cross-repository parent a PR names its own issue and nothing else |
| 8 | `Working conventions (every session) / Completion` | `## Working conventions (every session)` | the PR of an issue under a cross-repository parent carries no word for the parent |
| 9 | `Completion scope and release stages > Closure route / "Release-scope issues never complete through PR events"` | completion scope text | Under a cross-repository parent it is not at all |
| 10 | `Working conventions (every session) / Branches carry the identifier` | `## Working conventions (every session)` | under a cross-repository parent it carries only the feature slug |
| 11 | `Publishing specs (to-spec) / Closing the parent` | the to-spec binding | Under a cross-repository parent no PR switches to `Fixes <parent-ID>` |
| 12 | `Working conventions (every session) / Completion` | `## Working conventions (every session)` | a parent whose `Spec:` permalink names another repository is left to its lead |
| 13 | `Completion scope and release stages > Closure route / "An implementation PR that merges"` | completion scope text | only a session whose target is the lead records that stage |
| 14 | `Promotion path / "**Also merged on this team** names"` | a `## Promotion path` section | repositories on another team whose issues block, or are sub-issues of, this repository's |
| 15 | `Recording deviations / "Under a cross-repository parent, a deviation found"` | the to-spec binding | a deviation found in a member repository lands in the lead's spec file |
| 16 | `Retiring specs and plans / "Spec and plan files live"` | the to-spec binding | wherever it lands |
| 17 | `Retiring specs and plans / Reconcile the Deviations section` | the to-spec binding | appends any `Deviation not yet in spec:` bullet that the section lacks |
| 18 | `Retiring specs and plans / Reconcile the Deviations section` | the to-spec binding | `gh pr list --state open --limit <n> --json number,title,files` |
| 19 | `Retiring specs and plans / Reconcile the Deviations section` | the to-spec binding | `gh pr view <number> -R <owner>/<name>` |
| 20 | `Spine / Amend only at events` | a Spine section | leaves a member ticket's file list and its SPINE-TODO lines alone |

The bullets that open with the set's words in "Publishing tickets (to-tickets)" are the set's first placement and need `## Publishing tickets (to-tickets)`; they carry the line, the five causes and the fallback, the `blocks` and status report lines, the PR words, and the grant line.
