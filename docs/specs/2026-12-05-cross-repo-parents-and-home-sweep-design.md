# Cross-Repository Parents and the Home Sweep

**Date:** 2026-12-05
**Status:** Draft for review. The choices marked "(agreed)" were settled with your human partner: five in the design conversation of 2026-12-02 to 2026-12-05, and decisions 7, 16, and 18 on 2026-12-05, in answer to the first draft's open questions (decision 18 was narrowed there). The checks under "Open before building" were run on 2026-12-05 and their results are recorded there. Check 2 showed that decision 7's last two bullets described the status Action wrongly: they were rewritten, and your human partner confirmed the rewritten text on 2026-12-05 (open question 1). The check also raised open questions 4 and 5, which your human partner answered the same day with no change to the status Action. No question is open. Nothing else here has been reviewed.

This is the second of two specs that make the plugin work in the home repo pattern. The first, `docs/specs/2026-11-28-target-repo-and-folder-projects-design.md` (release 0.10.0), made every skill work against the repository a change lands in and left three things to this one: a parent whose sub-issues belong to different repositories, such a parent retired across repositories, and an orientation run across the repositories a home repository points at.

## Problem

**A feature that spans repositories has no parent the plugin understands.** A robotics feature can need a protocol change, firmware, a host service, and an operator console, each in its own repository with its own contract, project, and sometimes team. A to-spec parent belongs to one repository: its `Spec:` permalink names it, and `to-tickets` creates every ticket by that repository's rules. A ticket whose change lands somewhere else is created in the wrong project, on the wrong team, with the wrong labels, or is filed by hand as a standalone issue that nothing connects to the feature.

**Nothing on an issue says which repository its change lands in.** In a project marked shared, orientation ties an issue to a repository through its own or its parent's `Spec:` permalink, a PR attachment, or a path record (`references/folder-projects.md`, "Shared projects"). Under a parent led by another repository the permalink names the lead, so a child is tied to the lead whenever the two repositories share a project, and to nobody until its first PR. One project shared by a dozen firmware repositories shows the same unstarted child as possibly theirs in every one of them.

**Orientation shows one repository and nothing across its edge.** `orient-spine` lists what is in flight in this repository's projects. It does not show this repository's part of a feature led elsewhere before that part is started, a blocker that sits in another repository, or the work elsewhere that waits on this repository.

**No run answers "what is pending across the repositories I work across".** `references/target-repo.md` ends with "no skill sweeps the repositories a home repository points at". A developer in a home repository runs orientation once per repository and joins the results by hand.

**A spec in one repository cannot record what another repository built.** Deviations are appended to the spec file on the ticket's branch, and retirement reconciles them in the spec's repository. A session working a ticket in another repository has no branch that holds the spec.

## What this was checked against

The design was checked against one real organization of about 110 repositories (read 2026-12-02; not named here). What it showed:

- Tracker contracts already tell sessions to file a protocol decision in the protocol repository and each consumer's implementation in that consumer's project, linked by relations. That is a lead repository in practice.
- Two Linear teams are in use, and one catalog system spans both. Cross-team parents and relations are the normal case there, not an edge case.
- Several projects are shared by many repositories; the largest by about fourteen.
- The organization's handbook already prescribes the session shape: scope from the folder that holds the clones and edit nothing there, one editing session per repository, land in dependency order.
- A service catalog and repository custom properties already record which repository belongs to which system and what depends on what.

## Terms

- **Lead repository:** the repository whose `docs/specs/` holds a spec. It is the target of the `to-spec` run and is recorded nowhere else.
- **Member repository:** a repository, other than the lead, that a ticket of that spec lands in.
- **Cross-repository parent:** a to-spec parent with at least one sub-issue whose `Lands in:` line names a repository other than the lead.
- **Home repository:** as in the first spec: a repository sessions start in to reach others. It has no contract.

## Decisions

The lead repository and its parent:

1. **A system-wide spec lives in a lead repository, and the lead is wherever `to-spec` runs (agreed).** No contract line, label, or file names a lead. A person picks it when they start the spec; the README gives the rule of thumb: the furthest-upstream repository that changes (the protocol repository for a protocol change), otherwise the repository where acceptance is shown. The plugin never picks a lead and never moves a spec between repositories. A separate system repository that holds specs, and an in-flight spec kept as a Linear Document, were both considered and rejected (see "Considered and rejected").
2. **The parent is the lead's ordinary to-spec parent.** It is created by the lead's rules under "Where issues live" and identified by its `Spec:` permalink, as today. Nothing is stored on the parent to mark it as cross-repository: it is one when a sub-issue's `Lands in:` line names another repository. An umbrella or program project stays a place where people file program-level decisions; the plugin creates no parent there, which keeps the rule that a repository creates only in its own projects.
3. **Completion scope is the lead's.** The lead's "Completion scope at publishing" rule decides whether the parent is release scope. A spec that promises the whole system working, in a lead with release tracking on, gives a release-scope parent that closes only through the lead's closure route with acceptance evidence. Otherwise the parent is implementation scope.

Tickets that land in another repository:

4. **Each ticket names the repository it lands in, in one description line (agreed).** `Lands in: https://<host>/<owner>/<name>`, on a line of its own. When a spec's tickets land in more than one repository, every ticket carries the line, the lead's own included.
    - The step that creates the ticket writes the line. The plugin never rewrites it on an inference; a person changes it when the work moves.
    - It names a repository the way a `Spec:` permalink does and is compared the same way: by host, owner, and name, without regard to case. When the names differ only because a repository was renamed, transferred, or cloned from a fork, ask.
    - Two such lines on one issue, or a line that does not parse, read as no line. Orientation queues `lands-in line unreadable: <ID>` for one it meets.
    - This supersedes one clause of the first spec, whose "Out of scope" lists "a per-issue repository label, custom field, or description line". The label and the custom field stay out. The reason given there was that a per-issue marker "has to be applied and kept true on every issue, by people and agents alike, forever". This line is narrower: it is written once, by the ticket-creating step, only under a parent that already carries a repository-naming line of the same kind, and an issue without it falls back to today's tests.
5. **A ticket is created by the rules of the repository it lands in.** The ticket's target is that repository (`references/target-repo.md`): its contract supplies the team id, the project, the labels, and the access restriction, and the ticket is a sub-issue of the lead's parent.
    - **Project:** the member's home project, which is what `references/folder-projects.md` already says for a sub-issue under another repository's parent; the approved spec or plan may name another of that repository's projects for one ticket, as today.
    - **Team:** the member's. Linear allows a sub-issue on a different team from its parent ("Sub-issues can be assigned to any team or member in the workspace, not just the parent issue's team", https://linear.app/docs/teams, read 2026-12-05).
    - **The member must be readable.** The session resolves it to exactly one path under the naming rule and reads its contract. When it cannot (no path, no contract, or a contract naming another tracker), it says so and asks. With nobody to answer, the ticket is created in the lead's home project under the parent, with its `Lands in:` line, and the report carries `SYNC-TODO: place <ID> in <repository>`. Tracking is not dropped, and nothing is created under guessed settings in another repository's project.
    - **One ticket, one repository.** Under a cross-repository parent a ticket never spans repositories. The first spec's recommended answer to a spanning issue (one issue per repository, joined by `blocks`) is the rule here.
6. **Order across repositories is the `blocks` relation, and "merged" is read from Linear.** The provider's ticket blocks the consumer's, across projects and teams. A blocker in another repository clears by the contract's existing reading: a completed state, a non-final status on this path, or a status listed under "Also merged on this team"; a status the contract does not recognize counts as not merged and is reported.
    - The paragraph under `Also merged on this team` is reworded: the line also takes the non-final path statuses of repositories on another team whose issues block, or are sub-issues of, this repository's. The line keeps its name, because the status Action parses it. A sub-team that inherits its parent team's statuses needs no entry beyond what the parent team's repositories need.
    - Linear accepts a `blocks` relation across teams, and a sub-issue on another team than its parent, through the MCP tools and through GraphQL ("Open before building" item 1, run live 2026-12-05). If a write is refused all the same, the ticket is still created and the report carries `SYNC-TODO: add blocks <blocker ID> -> <blocked ID>`.
7. **Under a cross-repository parent a PR names its own ticket and nothing else (agreed).** Every PR, in the lead and in each member, carries `Fixes <ticket ID>` by its own contract and no word for the parent: not `Part of`, and never `Fixes <parent ID>`. Hierarchy alone links it.
    - A member cannot know the lead's scope rules, and `Part of` applies pre-merge statuses to a release-scope parent, which the closure route forbids.
    - The last PR to merge can be in any repository, so no repository's PR can be trusted to close the parent.
    - The parent moves by the lead's status Action, which already follows a to-spec parent's sub-issues wherever they sit ("Open before building" item 2), or by the existing hand rule: a session that finds a to-spec parent open with every sub-issue merged or canceled, at least one merged, sets the entry step's status.
    - The Action reads each implementation-scope sub-issue by identifier, whatever its project or team, and gives a parent with no PR of its own the lowest step any of them reached, canceled ones aside. A ticket with a PR in the lead counts at its evidenced step. A ticket that lands elsewhere counts by its Linear status: a status named like one of the lead's path statuses at that step, a completed state at the last step, and a status listed under "Also merged on this team" at the entry step. So the parent follows the slowest ticket across repositories, in a path of any length, and the Action does not change for it. This replaces the first draft's bullet; your human partner confirmed it on 2026-12-05 (open question 1).
    - A ticket at any other status keeps the parent where it is, and the Action prints nothing for it. That stays as it is: the lead's orientation names the ticket (decision 12; open question 5, answered 2026-12-05). Statuses are matched by name, so two teams that use one name for different stages are read as the same step.
    - In a project a member's contract also lists, the member's status Action follows the lead's parent too, once a path status is set on it, and prints `spec in another repository: <ID>` on every run; in a project marked shared it does both only once the member has a PR for one of its tickets. That is accepted, and the Action does not change for it (open question 4, answered 2026-12-05). `references/settings-validation.md` gives the line its second meaning: the parent is led from the repository its permalink names, and nothing needs fixing. Where the two contracts name different paths, the member's run can set a status the lead's path lacks, and the lead's run reports `path not advanced: <ID> (at <status>)` until the member's run completes the parent; the same reference says so under that line. This was read from the code and not run.
8. **Starting work checks the line.** At Start work, when the issue carries a `Lands in:` line that names a repository other than the target, the lifecycle skill says so and asks before the claim: it is the wrong issue, the wrong repository, or a stale line.

The spec file from a member repository:

9. **A member reads the spec in the lead.** A ticket links its parent in Linear, and the parent's `Spec:` permalink gives the approved text. For the Deviations recorded so far, read the spec at its path on the lead's entry branch: from the lead's work tree when the session can reach it (`git -C <lead> fetch`, then `git -C <lead> show <remote>/<entry branch>:<spec path>`), otherwise at the entry-branch URL. A member never runs the spec-parent lookup for it: that lookup keeps permalinks naming the member, and finds nothing.
10. **A deviation found in a member repository lands in the lead's spec file (agreed).** The bullet is appended to `## Deviations` in the lead, as a commit that touches the spec file alone, landed the way the lead's publishing step lands a spec: pushed where the lead's entry branch accepts pushes, otherwise as a PR holding only the spec file. The PR body says `Related to <ticket ID>`, and neither the branch name nor the title carries an identifier. The ticket's completion comment gets the usual `Deviation recorded in spec: <short name>` line.
    - **When the session cannot write to the lead** (not reachable, no grant, or a refused write), the completion comment carries the whole bullet under `Deviation not yet in spec: <short name>`, and the report carries a `SYNC-TODO:` line naming the lead and the spec path.
    - Other repositories see the deviation as soon as it reaches the lead's entry branch, which is why the file is the first route and the comment the fallback.

Whose issue it is:

11. **`Lands in:` decides the tie before the parent's permalink does.** The orientation tie test in `references/folder-projects.md` becomes: an issue with a readable `Lands in:` line is tied to the repository the line names, and its parent's `Spec:` permalink ties it to nothing. An issue without the line is tied as today. A PR attachment of this repository and this repository's path record still tie an issue whatever its line says, since they are evidence of work here; orientation then queues `lands in <repository>, worked here: <ID>`.
    - In a project marked `no`, an issue whose line names another repository is another repository's work in a project that claims to have none: orientation queues `shared line may be wrong: <project>`, and the audit warns (decision 17).
    - The status Action does not read the line. A member's ticket moves by its own PR, as any issue does.

Orientation for one repository:

12. **The briefing gains three sections, each printed only when it has a row.** All three read Linear and Git and write nothing.
    - `## Led elsewhere`: open issues in this repository's projects, or tied to it by `Lands in:`, whose parent's `Spec:` permalink names another repository. Columns: Issue, Title, State, Parent, Lead. It shows this repository's part of a feature before that part is In Progress, which the In flight table cannot.
    - `## Waiting on`: open issues of this repository with a `blocks` source that has not merged and was not canceled, where the blocker is not this repository's. Columns: Issue, Blocked by, Blocker's state, Where. "Where" is the blocker's `Lands in:` repository, or its project and team key when it has no line.
    - `## Others wait on`: open issues of this repository that block an open issue that is not this repository's. Columns: Issue, State, Blocks, Where.
    - A blocker at a status the contract does not recognize is listed as not merged, with `(status not recognized)`.
    - A sub-issue of one of this repository's open to-spec parents at a status the contract does not recognize queues `status not recognized: <ID> (at <status>)`. The status Action holds that parent and prints nothing (decision 7), so this is where the hold shows. The usual cause is a member team's path status missing from the `Also merged on this team` line.
    - "This repository's" means: in one of its projects, and, where that project is marked shared, tied to it.
    - The MCP's single-issue read returns an issue's relations and its listing does not ("Open before building" item 3). The sections read relations with one added recipe in `references/graphql.md`, or, where GraphQL is unavailable, with one single-issue read per open issue of this repository and one more per related issue: the MCP's relation entries carry an identifier and a title, and no state, team, or project. The GraphQL recipe returns each related issue's state, team, project, and description in the same request. Most of its reply is description text (item 3), so the recipe keeps, client-side, only the `Lands in:` and `Spec:` lines of each description.

The home sweep:

13. **`orient-spine` can sweep; no skill is added.** A sweep reads several targets in one run and prints one merged briefing. It starts in two ways:
    - Your human partner asks for it, from any session, naming the repositories or saying "the repositories this one points at".
    - `orient-spine` is run with no target from a name or a contract, in a repository with neither spine nor contract. Today it says so and asks whether another repository was meant. It now offers both answers: name one repository, or sweep. When that repository carries the home block and nobody is there to answer, it sweeps, because the run writes nothing.
14. **The scope of a sweep is the repositories the home repository's own instructions point at (agreed).** A home repository holds instructions and pointers only: no contract, no project, no spine, no status, and no spec.
    - The sweep reads the pointers in the instruction file that carries the home block. It reads that file from disk at the home repository's root and does not rely on what the agent loaded: `AGENTS.md`, `CLAUDE.md`, and any file either imports with `@`, taking the one that holds the `linear-tracking-home` markers ("Open before building" item 6). It resolves each pointer to exactly one existing path under the naming rule in `references/target-repo.md`, and prints the list it resolved and the names it could not resolve before it reads anything else.
    - The plugin defines no pointer format and stores no list of its own. How a home repository's pointers are written, generated, or kept in step with a service catalog is the organization's business. No work session reads GitHub repository properties, as today.
    - A home repository may be shared: committed, and cloned by each developer beside the repositories it points at. Several home repositories can then point at one set of clones. The README says so; nothing in the plugin depends on it.
15. **Each repository in a sweep is read as its own target.** Its contract's ids, its GraphQL copy, its access restriction, and `git -C` against its work tree, after the same fetch single-repository orientation runs.
    - No contract, or a contract naming another tracker: listed under `Untracked`, one line.
    - A contract and no spine: read anyway. The work map and the claim check need the contract, not the spine; the row says `no spine`.
    - Ids Linear does not return: listed under `Not read` with the two next steps of the id rule, and the sweep goes on.
    - A project that several swept repositories use is read once. Its issues are attributed by decision 11's test, and one tied to none of them is listed once under the project as `repository not known`.
16. **The merged briefing is short per repository and full across them (agreed).**
    - **Header:** the repositories read, untracked, and not read.
    - `## Cross-repository features`: each open cross-repository parent seen from any target, once: Parent, Title, Lead, State, and per repository the count of open and merged tickets.
    - `## Blocked across repositories`: each open `blocks` edge whose two ends land in different repositories: Waiting issue and its repository, Blocker and its repository, Blocker's state.
    - `## By repository`: one row each: In flight, Claims to check, Release obligations, Warnings, and the path to pass to `orient-spine` for the full briefing.
    - A sweep writes no file and makes no Linear write, in the home repository or in any target.

Retirement across repositories:

17. **The lead retires the spec, on the existing trigger read across every ticket.** The parent has merged, or reached Done for a release-scope parent, and each implementation-scope ticket has merged or been canceled, wherever it lands, by decision 6's reading. The lead's reconciliation step also reads each member ticket's completion comment and appends any `Deviation not yet in spec:` bullet that the section lacks. A canceled member ticket is a Dropped candidate, as any canceled sub-issue is. The Document is created where the existing rule puts it, and the ledger row goes in the lead.
    - A member repository retires nothing for the spec. A plan file a member wrote for its own ticket retires by that repository's rules.
    - A ticket at a status the lead's contract does not recognize stops retirement and is named, as it stops a blocker from clearing.
18. **Spines stay one per repository, and a member's spine is checked for contradictions before its tickets are created (agreed, narrowed 2026-12-05).** The spine walk at publishing reads the lead's spine. When a spec's tickets land in a member that has a spine, the session also walks those tickets' scope against that spine's `C` and `A` statements, before it creates any of the spec's tickets: a contradiction stops for your human partner. A member that cannot be read is not checked, and the report says so.
    - **Nothing amends a member's spine at ticket creation.** A new project-level fact for the member reaches its spine through that repository's own amendment events: the retirement of a plan it wrote for its ticket, or your human partner's request. A member ticket worked with no plan file has no automatic event; the fact waits for a request.
    - The first draft also ran `amend-spine` against the member with trigger `spec approved`. That is dropped (your human partner, 2026-12-05): a member's spine changes when work lands in that repository, not when another repository's spec is approved.
    - The lead's retirement amends the lead's spine only. There is no cross-repository spine.

Setup, migration, and audit:

19. **Migration proposes one more named edit set, "cross-repository text".** It is one approved set, shown as exact diffs wherever the installed text differs: the bullets added to "Publishing tickets (to-tickets)" (decisions 4, 5, and 7, opening with the fixed lead `**Tickets that land in another repository.**`); the member clause in that section's "Spine walk before publishing" bullet (decision 18); the PR-words clause in the Status flow and Completion bullets; the paragraph under `Also merged on this team`; the member rule in "Recording deviations"; and the comment sweep in "Retiring specs and plans" step 1. A declined set leaves `SYNC-TODO: cross-repository text not installed`. Setup asks no new question.
20. **The audit gains two rows** in `references/settings-validation.md`:

    | Check / scope | Expectation | Result rules |
    |---|---|---|
    | Lands-in lines / project | For each of this repository's projects marked `no` or unmarked: no open issue in it carries a `Lands in:` line naming another repository | One that does: `WARN`; another repository's work sits here, so set the shared line to `yes`. A project marked `yes` is `N/A`. |
    | Cross-repository text / contract | When an open issue in this repository's projects carries a `Lands in:` line, or one of this repository's to-spec parents has a sub-issue that does, the installed contract carries the lead of decision 19 | Missing: `FAIL`; skills outside this plugin create every ticket by this repository's rules and write `Part of` for a parent they cannot see the scope of. No such issue: `N/A`. |

21. **Fundamentals keeps its ten invariants.** Three sentences change. "Entity mapping" gains, in the unit-of-work row: under a parent whose spec lives in another repository, the unit carries one `Lands in:` line naming the repository its change lands in, and is created by that repository's contract. The in-flight document row gains: a session in another repository records a deviation in the spec's own repository. "Project spine" gains: an orientation run may read several repositories that a home repository points at; it derives the same picture for each and writes nothing.

## Architecture

New files:

- `references/cross-repo.md`: decisions 1 to 11 and 17 as a procedure: what a lead is, the `Lands in:` line and how it is compared, creating a ticket against a member, PR words under a cross-repository parent, reading the spec and recording a deviation from a member, the tie rule, and retirement across repositories. Skills cite it; the contract's bullets restate the parts outside frameworks need.
- `tests/cross-repo-scenarios.md` with `tests/cross-repo-validation.md`, and `tests/test_cross_repo_contract.py` for the fixed lead and the strings this spec names.

Changed files:

- `skills/orient-spine/SKILL.md`: section 1 step 1 (the two answers, and when it sweeps); section 2 (the relations read and the three views of decision 12); section 3 (the tie test of decision 11 and its two warnings, and decision 12's `status not recognized` line); section 5 (the three sections, and the sweep's briefing); section 6 (offers after a sweep name a repository, never a write); a new section for the sweep's procedure (decisions 13 to 16); Common Mistakes.
- `skills/linear-tracking/SKILL.md`: step 3 (decision 8); the PR-words guidance and the "Whatever the contract's version" paragraph (decision 7 for a parent whose permalink names another repository); "Finish once" (the deviation routes of decision 10); the closing sentence on creating issues (decision 5).
- `references/target-repo.md`: "One issue in several repositories" (one ticket per repository under a cross-repository parent); the last line, which becomes: every skill that writes works on one target per run, and `orient-spine`'s sweep reads several and writes to none.
- `references/folder-projects.md`: the tie test and the briefing bullet under "Shared projects"; the children rule's pointer to `references/cross-repo.md`.
- `references/graphql.md`: the relations recipe, with its client-side reduction of descriptions; the issue fields decision 12 reads on related issues (state, project, team, description for the line); the description filter the audit's `Lands-in lines / project` row uses; the create-issue note on `parentId` across teams; each sub-issue's state name in the open-parents recipe, which reads only the state type today, for decision 12's `status not recognized` line.
- `references/settings-validation.md` and `skills/validate-linear-settings/SKILL.md`: the two rows; glossary lines for the new orientation warnings; the second meaning of `spec in another repository: <ID>` and the cross-repository cause of `path not advanced: <ID> (at <status>)` (decision 7).
- `skills/migrate-linear-tracking/SKILL.md` and `references/migrate-retrofit.md`: the third edit set and its `SYNC-TODO:` line.
- `templates/issue-tracker.linear.md`: "Publishing tickets (to-tickets)"; the Status flow and Completion bullets; the `Also merged on this team` paragraph; "Recording deviations"; "Retiring specs and plans" step 1 and its trigger paragraph. No placeholder is added.
- `templates/status_action.py` and `templates/status-action.yml`: no change. "Open before building" item 2 found that a followed to-spec parent already reads every sub-issue from Linear, on any team. Open questions 4 and 5 asked whether to change it, and both were answered with no change.
- `references/fundamentals.md`: decision 21's sentences.
- `README.md`: "Home repositories" (shared home repositories, picking a lead, the sweep, and a note that a Linear initiative over the same projects gives people in Linear the roll-up, which the plugin neither reads nor writes); the file table; acceptance scenarios; "Out of scope".
- Earlier specs, Status annotations only: `docs/specs/2026-11-28-target-repo-and-folder-projects-design.md` (out of scope's "description line"; decision 12's "No skill sweeps a home repository's pointers"; decision 19's children rule for a ticket that lands in another repository; decision 25's tie test).

No skill is added or renamed, so both plugin manifests and the skill counts stay as they are. Version fields move at the next release, as a minor bump.

## Behavior

`acme/protocol` (team `PLAT`), `acme/firmware` (team `PLAT`, project shared with other firmware repositories), and `acme/console` (team `APP`) sit beside `acme/home-teleop`, a home repository with the home block and three pointers.

**Publishing.** A developer starts in `home-teleop` and runs `/to-spec` for a new haptic channel, naming `../protocol`. The spec lands in `protocol/docs/specs/`, and the parent is created in `protocol`'s home project. `firmware` has a spine; the session walks the firmware ticket's scope against it first and finds no contradiction. `/to-tickets` creates three tickets: one in `protocol`'s project, one in `firmware`'s home project with `firmware`'s labels, and one on team `APP` in `console`'s home project. Each is a sub-issue of the parent and carries its `Lands in:` line. The protocol ticket blocks the other two.

**A member that cannot be read.** `console` is not cloned. The session says so and asks. Unattended, it creates the console ticket in `protocol`'s home project with `Lands in: https://github.com/acme/console` and reports `SYNC-TODO: place PLAT-212 in acme/console`.

**Working a member ticket.** A session in `firmware` starts `PLAT-211`. Its line names `acme/firmware`, so the claim proceeds. Its blocker `PLAT-210` is at `In Staging`, which `firmware`'s contract lists under "Also merged on this team", so the blocker has cleared. The PR says `Fixes PLAT-211` and names no parent.

**The wrong repository.** A session in `console` is asked to start `PLAT-211`. The line names `acme/firmware`; the session says so and asks before any claim.

**A deviation in a member.** `firmware` ships a fixed retry where the spec asked for backoff. The session appends the bullet to the spec in `protocol` through a spec-only PR that says `Related to PLAT-211`, and the completion comment says `Deviation recorded in spec: retry policy`. A cloud session with no access to `protocol` puts the bullet in the comment under `Deviation not yet in spec: retry policy` and reports a `SYNC-TODO:` line.

**Orientation in a member.** `/orient-spine` in `firmware` prints `PLAT-211` under `## Led elsewhere` while it is still Todo, and under `## Waiting on` until `PLAT-210` merges. In another firmware repository that shares the project, `PLAT-211` is not tied: its line names `acme/firmware`.

**The sweep.** `/orient-spine` in `home-teleop` offers one repository or a sweep. The sweep prints the three resolved pointers, reads each as its own target, and prints the haptic-channel parent once under `## Cross-repository features` with one open ticket per repository, the two open edges under `## Blocked across repositories`, and one row per repository. `console` has a contract and no spine: its row says `no spine`. Nothing is written anywhere.

**Closing and retiring.** The console PR merges last. No PR named the parent; `protocol`'s status Action sees every sub-issue merged and sets the parent's entry-step status. A later session in `protocol` reconciles the Deviations section, finds the comment-only bullet from the cloud session and appends it, creates the `Spec:` Document, adds the ledger row, and deletes the spec file. Nothing is retired in `firmware` or `console`.

## Existing repositories

Template changes do not reach installed contracts, so each change is traced for a repository configured before this design:

- **Orientation's three sections, the tie rule, and the sweep** live in the plugin's skill and references. They apply when the plugin is updated, and read `Lands in:` lines whoever wrote them.
- **Ticket creation and PR words** reach `to-tickets` and other outside skills only through the installed contract, so only after migration's cross-repository edit set. Until then a lead's `to-tickets` creates every ticket by the lead's rules, and a member's PR may say `Part of <parent>`. The lifecycle skill applies decisions 7 and 8 whatever the contract's version, and the audit's `Cross-repository text / contract` row fails once a `Lands in:` line appears.
- **A repository that never takes part in a cross-repository feature** sees no change: no line, no new section, both audit rows `N/A`.
- **The installed status Action** does not change: open questions 4 and 5 were both answered with no change. The parent rule was read in the template at 0.10.0; whether a script installed from an earlier release follows sub-issues the same way was not checked.
- **A home repository** needs nothing new. One without the home block is swept only when asked.

## Error handling

| Situation | Behavior |
|---|---|
| A ticket lands in a repository the session cannot resolve to one path, or that has no Linear contract | Say so and ask; unattended, create it in the lead's home project with its line and `SYNC-TODO: place <ID> in <repository>` |
| Linear refuses the sub-issue on another team, or the `blocks` relation | The create or the edge is reported, never redirected silently; `SYNC-TODO: add blocks <A> -> <B>` for an edge |
| Member's team is one the session's Linear access cannot read | The id rule of `references/target-repo.md`: no Linear write for that target, local fallback, both next steps |
| `Lands in:` names a repository other than the target at Start work | Say so and ask before the claim |
| `Lands in:` unreadable or repeated | Read as absent; orientation queues `lands-in line unreadable: <ID>` |
| `Lands in:` names another repository, with a PR or path record here | Tied here; orientation queues `lands in <repository>, worked here: <ID>` |
| `Lands in:` names another repository in a project marked `no` | Orientation queues `shared line may be wrong: <project>`; the audit warns |
| Blocker or ticket at a status the contract does not recognize | Not merged; named in the session's report; it stops the blocker clearing and stops retirement. Under the lead's status Action it keeps the parent where it is, with no report line; the lead's orientation queues `status not recognized: <ID> (at <status>)` (decision 12) |
| Deviation in a member, lead not writable | Bullet in the completion comment under `Deviation not yet in spec:`; `SYNC-TODO:`; the lead's reconciliation appends it |
| Sweep pointer does not resolve to exactly one path | Listed as unresolved before anything is read; never matched by similarity |
| Swept repository has no contract, or ids Linear does not return | `Untracked`, or `Not read` with the id rule's next steps; the sweep goes on |
| Sweep asked for in a repository with a contract | It sweeps the repositories named in the request; with none named, it runs for this repository as today |
| Cross-repository parent with every ticket merged or canceled and no status set | The lead's status Action sets the entry step's status; otherwise the existing hand rule |

## Considered and rejected

- **A system repository that holds system-wide specs, a project, and a spine.** It needs a contract, which makes it an ordinary target and a second place for facts a catalog and a handbook already hold; a cross-repository spine is already out of scope (`docs/specs/2026-09-20-project-spine-design.md`). It comes back only if features with no natural lead prove common.
- **An in-flight spec as a Linear Document.** It breaks the entity mapping (an in-flight document is a repo file, reviewed by PR) to avoid a small PR in the lead.
- **A marker on the parent.** Derived from its tickets' lines instead, so nothing has to be kept true in two places.
- **Summary lines from the status Action.** A scheduled job summary is not where a developer looks before picking up work, and it would add a cross-repository read to a script that reads one repository.
- **Linear project dependencies.** Project-level and end-to-start only: too coarse to say which ticket waits on which.
- **Amending a member's spine when another repository's spec is approved.** See decision 18.
- **A sweep that prints each repository's full briefing.** With many repositories it buries the two cross-repository sections, which are the reason to sweep. The cost of one row each is a second run to see one repository's detail.

## Review against fundamentals

- Source-of-truth principle: Linear still holds what exists and where it stands; the spec stays a repo file linked by permalink; the new line is text on the issue. Holds.
- Config-as-flag: no new configuration. The lead is not recorded; a home repository still has no contract; no work session reads repository properties or a catalog. Holds.
- Entity mapping: changed, in decision 21. The `blocks` relation remains the only ordering edge.
- Core metadata: each ticket takes its own repository's labels and assignment rules. Holds.
- No-duplication comments: one completion comment per ticket. A comment-only deviation is that comment, not a second one. Holds.
- Access ladder: per target, as the first spec made it; an unreadable member falls to a create in the lead plus a `SYNC-TODO:`, so tracking is never dropped silently. Holds.
- GitHub integration rule: no status is set ahead of its evidence. Dropping the parent's PR word removes a route; it adds none. Holds.
- Completion scope: the lead's rules decide the parent's scope and closing; merged is read by the existing definition. Holds, with the reworded `Also merged` paragraph.
- Project spine: one per repository; current state is still derived and never written; the sweep is a wider read. Changed in wording only, in decision 21.
- Lifecycle skill and activation, Escalation criteria: unchanged.

## Testing

- `tests/cross-repo-scenarios.md`: tickets created for a member on the same team, on another team, and on a sub-team with inherited statuses; a member that is not cloned, attended and unattended; a member ticket that contradicts the member's spine, one that does not, and a member with no spine; a refused cross-team relation; Start work with a matching, a differing, a repeated, and an absent line; PR words under a cross-repository parent in the lead and in a member, release scope and implementation scope; a blocker in another repository at a completed state, at a listed status, and at an unrecognized one; a sub-issue at an unrecognized status under the lead's open parent, seen from the lead's orientation; a deviation with the lead writable and not; the tie test in a shared project with the line naming this repository, another, and none, each with and without a PR here; the three orientation sections present and absent; a sweep with a tracked repository with and without a spine, an untracked one, an unresolved pointer, ids Linear does not return, and a project two swept repositories share; a sweep asked for from a tracked repository; retirement with every ticket merged, with one at an unrecognized status, and with a comment-only deviation; the parent closed by the Action and by the hand rule.
- `tests/test_cross_repo_contract.py`: the fixed lead and each `SYNC-TODO:` and warning string appear where the skills and the template name them; the contract template's placeholder set is unchanged.
- `tests/test_status_action_*.py`: no code change to cover, but the design now relies on this behavior, so the cases are added where the existing files lack them: a followed to-spec parent with sub-issues in another project and on another team, at a same-named path status, at a completed state, at a listed "Also merged" status, and at an unrecognized status; and the lead's parent seen from a member's run in a project both list, with the same path and with a different one (decision 7).
- `tests/settings-validation-scenarios.md` with its results file: the two rows. `tests/lifecycle-scenarios.md` with its validation file: decisions 7 and 8.
- README acceptance scenarios, appended after the last existing one: publishing a cross-repository spec from a home session; a member session working and deviating; orientation in a member; the sweep; retirement in the lead.
- Static checks: `git diff --check`, referenced paths, both manifests parsed, placeholders and markers matched to the skills that render them.

Runs against scratch repositories with supplied Linear responses are labelled simulated. Cross-team writes, the status Action on a real repository, and both-agent behavior in a home repository need live environments and stay explicitly unverified where those are unavailable.

## Open questions

None is open. The first draft raised three, which your human partner answered on 2026-12-05. The checks under "Open before building" then reopened the first and raised two more; all three were answered the same day.

1. **Decision 7's last bullets (reopened, then answered).** The first draft said an implementation-scope parent with no ticket in the lead stops at the entry step's status in a multi-step path, and the answer was that a person sets the later statuses. That rested on a wrong reading of the status Action: it already gives the parent the lowest step across every sub-issue, on any team (check 2). Decision 7 now describes that. The choice was: keep it, which needs no Action change; or have the Action stop counting tickets that land elsewhere, which changes how every to-spec parent is followed. Answer: keep it.
2. **Decision 18.** Whether to walk a member's spine when its tickets are created. Answer: keep the contradiction check, drop the amendment.
3. **Decision 16.** One row per repository in a sweep, or each repository's full briefing. Answer: one row.
4. **A member's Action in a project it shares with the lead (from check 2, answered).** When the lead's parent sits in a project a member's contract also lists, the member's run meets a parent whose `Spec:` permalink names another repository. Before the entry step, once every ticket has merged, it prints `spec in another repository: <ID>`. Once the lead's Action has set a path status, the parent has no PR attached (decision 7), so it looks like a parent a person approved: the member's run follows it as well and prints the line on every run (in a project marked shared, only once the member has a PR for one of its tickets). The Action only moves an issue forward. Where the two contracts name the same path, both runs reach the same status. Where the member's path has a status the lead's lacks, the member's run can set it on the lead's parent, and the lead's run then reports `path not advanced` until the member's run completes the parent. This was read from the code and not run. The choice was: accept it and document the line's second meaning in `references/settings-validation.md`; or have the Action never follow, as an approved parent, one whose permalink names another repository, which also changes what happens after a rename or transfer. Answer: accept it and document it (decision 7). A status the lead's path lacks is written only where two repositories that list one project have different paths.
5. **A ticket at an unrecognized status holds the parent silently (from check 2, answered).** The lead's Action keeps the parent where it is and prints nothing. The cause is usually a member team's path status missing from the lead's `Also merged on this team` line. The choice was: leave it to orientation, with no Action change; or add a report line to the Action, which every installed script then needs through migration. Answer: leave it to orientation. The first wording of this question said orientation already lists such a ticket; decision 12 had that only for a blocker, so it gains the `status not recognized: <ID> (at <status>)` line for a sub-issue.

## Open before building

The seven checks were run on 2026-12-05. Each result says how it was established: a read of this repository's code, Linear's documentation, a read of one live workspace through the Linear MCP tools or through GraphQL, a live write, or not run. Item 1 was run with three scratch issues through the MCP tools and a fourth through GraphQL, at your human partner's go-ahead; all four were canceled, then moved to the trash. The GraphQL requests in items 1, 3, and 5 were sent with a personal API key, at the same go-ahead.

1. **`blocks` across teams, and a sub-issue on another team.** Confirm in a live workspace that Linear accepts a `blocks` relation between issues on different teams, and between a team and its sub-team, through the MCP tools and through GraphQL; confirm the same for creating a sub-issue with a `parentId` on another team.
    - **Done through the MCP tools and through GraphQL, by live writes.** Through the MCP tools, three scratch issues: one on a team, one on an unrelated team, and one on a sub-team of the second.
    - A sub-issue on another team than its parent was accepted, both at create and when `parentId` was set on an existing issue.
    - `blocks` between a team and its sub-team was accepted at create (`blockedBy`); `blocks` between two unrelated teams was accepted on update. Each relation read back from both ends, and a removal was accepted.
    - Seen on the way: the sub-team's statuses carry the parent team's names under ids of their own. Decision 6's sentence on sub-teams holds because statuses are matched by name.
    - The MCP offers no issue delete, so the three issues were canceled.
    - Through GraphQL, with a fourth scratch issue created at Canceled: `issueCreate` with a `parentId` on an unrelated team was accepted; `issueUpdate` then set `parentId` to an issue on the sub-team, and back to the one on the unrelated team. `issueRelationCreate` of type `blocks` was accepted between unrelated teams and between a team and its sub-team; both read back from each end (`relations` and `inverseRelations`), and `issueRelationDelete` removed them.
    - **Still open:** a private team. Decision 6's fallback (`SYNC-TODO: add blocks ...`) stays for a write that is refused.
2. **What a followed to-spec parent does with sub-issues outside the run's project listings.**
    - **Done, by code read** (`templates/status_action.py`: `_capped`, `parent_cap`, `Order.step_index`, `linear_merge_state`, `_lookup`, `decide`).
    - They are read. Each child identifier is looked up on its own, with no project or team filter; the children list is paged, so the count is not capped.
    - How they count: a sub-issue with a PR in this repository at its evidenced step; any other by its Linear status, as decision 7 now says. A release-scope sub-issue and one gone from Linear are left out; a canceled one does not lower the parent. The parent takes the lowest step of the rest, and no step when one of them has none.
    - This is decision 6's reading with one difference: a status the contract does not recognize holds the parent and is not reported (open question 5; orientation reports it, decision 12).
    - The parent itself must be open on the contract's team; that is the lead's team, so it holds.
    - Found on the way: a member's run can also follow the lead's parent in a project both list (open question 4; accepted, decision 7).
    - No Action change is needed for decision 7. Not run against a live repository.
3. **What the Linear MCP's issue calls return for relations, and the cost of the relations recipe.**
    - **Done for the MCP, by a live read.** The single-issue read returns relations when asked, grouped as `blocks`, `blockedBy`, `relatedTo`, and `duplicateOf`. The listing call returns none. Decision 12 is reworded to match.
    - One entry inside `blocks` or `blockedBy` is the related issue's identifier and title. Its state, team, project, and description need a second read, which decision 12 now counts.
    - **Measured through GraphQL,** on a draft of the recipe in a workspace of about 240 issues: the open issues in one team's projects, each with its parent and both relation directions, and each related issue's state, team, project, and description.
    - One request returns a related issue's state, team, project, and description with the relation, so GraphQL needs no second read.
    - Reported complexity (the `x-complexity` response header) was 149 with relation pages of 10, 291 with 20, and 717 with 50. It did not change with the outer page size (25, 50, 100, or 250) or with the team and projects asked for. The limit headers on the same replies read 3,000,000 complexity points and 2,500 requests.
    - 74 open issues with 24 relation entries came back in one page, in 0.3 to 0.4 s.
    - Size is the cost: that reply was 188 KB, and 35 KB with no description selected. Decision 12 now has the recipe keep only the `Lands in:` and `Spec:` lines of each description.
    - **Not run:** a project of thousands of issues; none was available.
4. **`Related to <ID>` in a PR of one team's repository, for an issue of another team.**
    - **Confirmed by documentation only.** "Related to" creates a reference-only link that does not change the issue's status, and Linear's own example links issues with different team keys from one request (https://linear.app/docs/gitlab, whose keywords the GitHub guide shares; read 2026-12-05).
    - **Not run** against a live PR.
5. **Finding `Lands in:` lines for the audit row.**
    - **Done, in part.** The MCP listing's text search is not a substring match: a search for the line's lead returned unrelated issues. The audit row therefore uses the GraphQL filter `description: { containsIgnoreCase: ... }` inside the project filter of `references/graphql.md`; the status Action's `spec_parents` already uses the same filter for `Spec:` permalinks.
    - **Run through GraphQL.** The filter matches a substring without regard to case: a phrase from one scratch issue's description found that issue and no other, typed in lower case and in upper case. No issue in the workspace carries a `Lands in:` line, and a search for the line's lead returned none.
    - Reported complexity was 4 for a page of 100 or of 250, with and without the team and project filters. A scan of the whole workspace, about 240 issues, took 0.2 to 0.3 s.
    - **Not run:** a project of thousands of issues; none was available.
6. **How Codex and Claude Code expose a home repository's instruction file to a skill.**
    - **Done for Claude Code, from this session and `README.md`; Codex was not run.** A Claude Code session here loaded the root `AGENTS.md` with no `CLAUDE.md` present. `README.md` ("The home block") records that Claude Code reads `AGENTS.md` natively only from v2.1.277 and that a `CLAUDE.md` shadows it, and that Codex builds its chain once from the repository root down to the directory the session started in.
    - What is loaded therefore differs by agent, version, and start directory, so the sweep reads the file from disk. Decision 14 now states the rule.
7. **A member's team that is private.**
    - **Confirmed in part.** Linear's documentation says a private team's issues are visible to its members only, and the API returns them only for a member's key (https://linear.app/docs/private-teams). The MCP read returned issues of a private team the signed-in account belongs to.
    - **Not run:** a private team the account does not belong to; none was available. `references/target-repo.md` ("Ids Linear does not return") already names "a team its access cannot read", so the id rule's report covers it without new text.

## Out of scope

- Any tracker contract, project, spine, spec, or status for a home repository; any pointer format, or any stored list of a home repository's repositories, in plugin configuration.
- A system repository, a cross-repository or initiative-level spine, and a spec that moves between repositories.
- Reading GitHub repository properties, a service catalog, or another repository's contract to discover what a sweep covers.
- Reading or writing Linear initiatives, saved views, or project dependencies.
- A per-issue repository label or custom field; a `Lands in:` line on issues that are not under a parent led by another repository.
- One issue spanning repositories under a cross-repository parent; moving an issue between teams or projects on the plugin's own inference.
- A sweep that writes anything, a sweep across Linear workspaces, and a sweep run by the status Action.
- Narrowing the status Action by the `Lands in:` line.
- Changing how skills outside this plugin find a contract from a home session.
- Updating installed contracts or installed Action scripts; `migrate-linear-tracking` is the path.
- Rewriting earlier specs or plans beyond the Status annotations.
