# Team Scope, a Derived Team, and an Optional Repository Property

**Date:** 2026-10-26
**Status:** Implemented on `feature/team-scope-and-repo-property`; live acceptance pending; superseded in part by `docs/specs/2026-11-28-target-repo-and-folder-projects-design.md` (decision 10's "every issue, retired-spec Document, wayfinder map, and spine back-link the plugin creates goes there": a folder project receives its folder's new work, and children and a retired spec's Document follow this repository's to-spec parent wherever it sits; decision 12's open-parent view that "stays scoped to the home project": orientation's views run across this repository's projects; the boundary review's "that definition stays home-scoped on purpose": a to-spec parent is an issue on the configured team whose permalink names this repository; Out of scope's "Creating anything in a non-home project" and "a per-issue choice of project at publish time": a repository creates in its home project or a folder project, and new top-level work goes to the project your human partner names or the one its paths give; decision 11 stands for projects this repository only works from)

## Problem

Two frictions surfaced in one workspace.

**A team move left four contracts silently wrong.** On 23 Oct 2026 Linear moved five projects (Linux Service, LegacyCore Lib, Manager, Glove Protocol & Wire Verification, Linux SDK) from team `Devs` (`DEV`) to its sub-team `Innovobot` (`INN`). The project UUIDs did not change; the team key and team UUID did. Four repositories had to be hand-edited, three files each, to keep their tracker contracts true. Setup asks for the team first and records it as an independent fact, so nothing ties it to the project it was chosen with. The settings audit could notice a project on the wrong team, but only when someone ran it, and nothing would have flagged the drift before an agent tried a `save_issue` with the stale team.

**Program-level work stops for a question every time.** The lifecycle skill's step 3 says to "verify it belongs to the configured team and project" and to ask before any write when the issue is outside that scope. Program-level issues legitimately live in another project of the same team: INN-60, the CI matrix for `legacycore` and `linux-service`, lives in the Linux SDK project, so a session in `legacycore` working INN-60 stops and asks every time. The project is the right place to create things (issues, Documents, maps, the spine back-link); it is the wrong boundary for which issues a session may work.

Both are fixed without touching the config-as-flag invariant (`references/fundamentals.md`): the committed `docs/agents/issue-tracker.md` stays trusted at runtime, and agents never probe Linear to rediscover it.

## Decisions

1. **The project is the machine key; the team is derived from it.** The plugin already requires exactly one project per repo and stores its id. At setup, migration, and audit time the team is read from the project's teams in Linear (`project.teams`) instead of being chosen first. The contract still records the team key and id, because the lifecycle skill needs them without a network call; they become derived values the audit can check for drift.
2. **Setup finds the project first.** `setup-linear-tracking` step 2 inverts its order: find the live project for this repo (by repo name across the workspace, with your human partner's confirmation) or create one, then derive the team. A project on several teams asks which one. Creating a project needs a team; the repository property (decision 4) is the default, otherwise setup lists teams and asks. The existing stop conditions stand: no project means no files written.
3. **Migration derives the same way.** Once the project is known (the adapter's live project, or the one the project trigger proposes), the retrofit lane derives the team from it. When the adapter's team is not among the project's teams, the manifest reports the disagreement and proposes rewriting the Team line to the derived key and id, as its own gate item. This covers both a hand-rolled adapter that names a team but no project (README scenario 5) and an installed contract after a team move. The repo-reachable candidate sweep matches both the old and the derived team key, because repo files still cite the old identifiers: Linear gives a moved issue a new identifier and redirects the old one ([Edit issues](https://linear.app/docs/editing-issues), read 2026-10-26). Each old-key identifier is resolved by lookup and kept only when it now sits on the derived team; one that does not resolve is listed in the manifest, not guessed.
4. **An optional GitHub repository custom property is the human-readable org signal.** If the hosting organization defines a repository custom property (default name `linear-team`, optionally also `linear-project`), its value names the team (by key, name, or id) and the project (by name or id). Setup offers it as the default; migration uses it the same way; the audit reports drift between it and the contract. It is read with `gh api repos/{owner}/{repo}/properties/values`, with the schema from `gh api orgs/{org}/properties/schema` and the owner type from `gh api repos/{owner}/{repo}`. It is read only in setup, migration, and `validate-linear-settings`: never in the lifecycle skill, never mid-task.
5. **The property is optional and its absence degrades to today's behavior.** An organization with no property schema, a repository with no value, a personal-account repository, a fork, a clone with no `origin`, or a missing or unauthenticated `gh` all mean: list teams and ask, as today. Setup and migration never fail because of the property; they note the outcome in one line. In the audit, absence is `N/A` with the reason.
6. **Property names are configurable in the contract.** A new line under "Where issues live" names them: `Repository property: team \`linear-team\`, project \`none\``. Either value may be another organization's own property name or `none` (not used). Setup records `linear-team` for the team unless your human partner names another or declines, and `linear-project` for the project only when the organization's schema defines it. A contract without the line (one that predates this design) reads no property; migration proposes the line.
7. **Precedence at setup and migration: the project's team in Linear wins.** When the property's team and the project's team disagree, your human partner is told, before anything is written, what each says and that the contract will record the project's team. The property is a default and a cross-check, not an authority; fixing it is an organization administrator's job in GitHub.
8. **Audit result rules.** The contract's team not among `project.teams` is `FAIL`: the contract is wrong for Linear. The contract's team differing from the repository property is `WARN`: the org signal is stale, or the contract is. No property line, `none`, no schema, no value, a personal-account owner, a fork, or no GitHub `origin` is `N/A` with the reason. `gh` missing or unauthenticated is `UNVERIFIED` with the exact next step (install the GitHub CLI, or run `gh auth login`).
9. **`gh` is the only GitHub access path, and it only reads.** No token-based curl ladder for GitHub. Every call is a GET: no `--method` other than GET, and no `-f`, `-F`, `--raw-field`, `--field`, or `--input`, which switch `gh api` to a write. If `gh` is missing, setup and migration skip the property with a one-line note. The plugin never provisions the property schema or values; the README documents the two calls an organization administrator runs.
10. **The home project stays required; the work scope becomes the team.** The configured project is the repo's home: every issue, retired-spec Document, wayfinder map, and spine back-link the plugin creates goes there, unchanged. Any issue in the configured team may be worked, whatever project it sits in. The lifecycle skill changes in exactly one place, step 3: "verify it belongs to the configured team and project" becomes "verify it belongs to the configured team; note its project". Out-of-team is still a stop-and-ask. Out-of-home-project is not; the session reports the issue's project when it differs from the home project.
11. **An optional `Also works issues from:` list declares regular extra projects.** Project names and ids of the team's other projects this repo regularly takes work from. Absent or `none` means no declared extras. It is a hint to orientation and the audit, not a gate: working an issue from an undeclared project of the team is still allowed and reported. Nothing is created in those projects, and no create path consults the list. Setup gains a step after the wayfinder offer that lists the team's other live projects and lets your human partner pick, defaulting to none. The audit checks every declared extra resolves to a non-archived project on the configured team.
12. **Orientation adds one line per declared extra project.** `orient-spine`'s open-parent-issues view stays scoped to the home project. After the In flight table it prints one line per declared extra project, listing that project's open issues assigned to the viewer or with an active branch in this repo. The claim check's `outside project` warning no longer fires for an issue in a declared extra project, since that line already reports it. Nothing else about the spine skills changes.
13. **Trust-the-config is unchanged.** No skill reads GitHub or re-derives the team at session start; `Trust these values; do not probe Linear to rediscover them` stays in the template. `references/fundamentals.md` keeps all its invariants; "Config-as-flag" gains two sentences (the team is derived from the project at setup, migration, and audit time, and a repository property may supply the default; the project is the repo's home for everything the plugin creates, while the team is the scope for the issues a session may work), and its audit-exception paragraph names the read-only `gh` property reads.
14. **"Exactly one home project per repo" stands.** The 20 Sept require-project spec's reasoning (no `none` branches; Documents and maps need a container) is not reopened. What it listed as YAGNI, "multiple projects per repo, a primary-plus-extras list", is partly superseded: the extras list now exists, but only as a scope declaration for working and auditing, never as a choice of where to create. Its decision 10 implicitly scoped which issues a session may work to the project; that implicit rule is superseded by decision 10 here. That spec's Status line is annotated superseded-in-part; nothing else in it changes.

## Contract shape

"Where issues live" in `templates/issue-tracker.linear.md`, after this change:

```markdown
## Where issues live

- Team: `{{TEAM_KEY}}` (id `{{TEAM_ID}}`)
- Project: `{{PROJECT_NAME}}` (id `{{PROJECT_ID}}`); both values are required. A config reading `none` here predates the project rule: ...
- Also works issues from: {{EXTRA_PROJECTS}}
- GitHub integration installed: `{{GITHUB_INTEGRATION}}`
- Repository property: team `{{TEAM_PROPERTY}}`, project `{{PROJECT_PROPERTY}}` (GitHub custom property names; ...)

The team is derived from the project: ...

Trust these values; do not probe Linear to rediscover them.

The project is this repo's home: ...
```

`{{EXTRA_PROJECTS}}` renders as `none` or a comma-separated list of `` `<name>` (id `<id>`) `` entries. The two property placeholders render as a property name or `none`. Setup step 6 and the migrate skill name every template placeholder.

## Architecture

Changed files, grouped by the three separable changes.

**Team derivation (decisions 1 to 3, 13 first sentence):**

- `skills/setup-linear-tracking/SKILL.md` step 2: project first, team derived from `project.teams`, several teams ask.
- `skills/migrate-linear-tracking/SKILL.md`: the contract-values table puts Project before Team and derives the team; the confirm gate's team line follows the project; the Team line rewrite reaches the gate; the report and the spine pointer step name a team that changed.
- `references/migrate-retrofit.md`: Inventory step 1 derives the team once the project is known and proposes the Team line rewrite; Detection lets a conformant adapter receive that rewrite; the candidate sweep matches both keys after a move.
- `templates/issue-tracker.linear.md`: the derivation note under "Where issues live".
- `references/graphql.md`: a project-teams lookup and a workspace project search by name.
- `references/settings-validation.md`: the `Team / project` row (the project row keeps archive and name checks; team association moves to the new row), and `AuditProject` returns team names.
- `references/fundamentals.md`: the derivation sentence.

**Repository property (decisions 4 to 9):**

- `templates/issue-tracker.linear.md`: the `Repository property` line with `{{TEAM_PROPERTY}}` and `{{PROJECT_PROPERTY}}`.
- `skills/setup-linear-tracking/SKILL.md` step 2: read the property before listing anything and present it as the default; disagreement is told before writing; step 6 lists every placeholder.
- `skills/migrate-linear-tracking/SKILL.md` and `references/migrate-retrofit.md`: the property feeds the project proposal and the team cross-check; the line is proposed as its own edit.
- `references/settings-validation.md`: the `Team / repository property` row, a "Repository property" section with the `gh` commands and the observed output shapes, and the report header.
- `skills/validate-linear-settings/SKILL.md`: step 1 reads the property names; step 4 collects the property with `gh`; the read-only boundary covers `gh api` reads.
- `references/fundamentals.md`: the property clause and the audit paragraph's `gh` reads.
- `README.md`: shipped-interface text, the administrator's two `gh api` calls, acceptance scenarios.

**Work scope (decisions 10 to 12, 14):**

- `skills/linear-tracking/SKILL.md` step 3 only.
- `templates/issue-tracker.linear.md`: the `Also works issues from` line (`{{EXTRA_PROJECTS}}`) and the home-project note.
- `skills/setup-linear-tracking/SKILL.md`: step 5b, "Offer extra work projects".
- `skills/migrate-linear-tracking/SKILL.md` and `references/migrate-retrofit.md`: the extras line proposed as its own edit, listing the team's other live projects.
- `skills/orient-spine/SKILL.md`: reads the list; one line per declared extra project; the `outside project` exception.
- `references/graphql.md`: the "Context and ownership" note compares the team and notes the project; a sibling recipe for open issues in an extra project assigned to the viewer or with a branch in this repo.
- `references/settings-validation.md`: the `Extra work projects / team` row and the report header's declared extras.
- `references/fundamentals.md`: the home-project and work-scope sentence.
- `README.md`: the Out of scope paragraph no longer reads as forbidding work from other projects.
- `docs/specs/2026-09-20-require-project-design.md`: Status annotation only.

Release packaging bumps every version field to the next minor. `docs/examples/` contract excerpts gain the two new lines so they keep matching the template.

## Behavior

**Setup in a repo whose organization sets `linear-team`.** `gh` reads `linear-team = INN` for `origin`. Setup searches live projects named after the repo, finds `LegacyCore Lib` on team `INN`, and confirms it. The team is derived (`INN`) and agrees with the property, so nothing extra is said. Had the project been on `DEV`, setup would say so before writing and record `DEV`. Had no project matched, setup would offer to create one on `INN`, the property's team, after confirmation.

**Audit after a team move.** The contract says `DEV`; `project.teams` returns only `INN`. `Team / project` is `FAIL` with the next step "run `migrate-linear-tracking`; it proposes the Team line rewrite to `INN`". If the property reads `INN`, `Team / repository property` is `WARN` and its next step says the property agrees with Linear, so the contract is the stale side.

**Migration after a team move.** The adapter is conformant and its project id still resolves. Inventory step 1 derives `INN`, finds the adapter's `DEV` is not among the project's teams, and lists the Team line rewrite at the gate with the reason. Accepted, the line is rewritten with the derived key and id; the candidate sweep looked for both `DEV-` and `INN-` identifiers. When `docs/agents/spine.md` names the old team, the migration offers an `amend-spine` run; it never edits the spine.

**A session in `legacycore` works INN-60.** The issue is on team `INN`, as the contract is, and sits in Linux SDK, not the home project. Step 3 verifies the team, notes the project, and proceeds; the report says the issue is in Linux SDK. If the contract declares Linux SDK under `Also works issues from`, orientation lists INN-60 on that project's line; either way nothing is created in Linux SDK.

**A session is handed an issue from another team.** Step 3 finds the issue's team is not the configured team and asks which issue applies before any tracker write, as today.

## Lifecycle trace

Every row of `skills/linear-tracking/SKILL.md`'s boundary table, checked for an assumption that the issue is in the home project:

| Row | Project assumption | Result |
|---|---|---|
| Start work | Blockers, ownership, self-assignment, In Progress, branch: team-level states and the issue itself | None |
| Stop for input | Needs Human is a team state | None |
| Resume or recover context | Re-reads the issue | None |
| Finish implementation | Completion comment and route; the last-dependency release check reads the release-scope issue wherever it sits | None |
| Advance a release stage | Scope label is a team label; evidence is in the issue | None |

Outside the table: the GraphQL "Context and ownership" recipe told sessions to compare team and project ids before writes; it now compares the team and notes the project. A to-spec parent is defined as an issue in the configured project; that definition stays home-scoped on purpose, because this repo created it and its contract governs its closing. A sub-issue whose parent is another repo's to-spec parent therefore lists `Part of <parent-ID>` and never closes or retires that parent; the owning repo's contract does. Retirement, Document creation, ticket publishing, and wayfinder maps are create paths and keep targeting the home project. A departure from a spec that lives in another repository has no spec file here to record into; the existing "record deviations per the contract" step applies only to specs in this repo.

## Error handling

| Situation | Setup and migration | Audit |
|---|---|---|
| `gh` not installed | Skip the property; one-line note | `UNVERIFIED`: install the GitHub CLI |
| `gh auth status` fails | Skip; one-line note | `UNVERIFIED`: run `gh auth login` |
| No `origin`, or not a GitHub host | Skip; note | `N/A`: no GitHub `origin` |
| Owner is a personal account | Skip; note | `N/A`: custom properties are organization-only |
| Repository is a fork | Skip; note | `N/A`: fork |
| Schema lacks the property, or no value set | No default; note | `N/A` with which |
| Schema unreadable (not an organization member) but values readable | Use the value if present | Use the value; reason names the unreadable schema |
| HTTP 403, 5xx, or unreadable values on an organization repo | Skip; note | `UNVERIFIED` with the HTTP status |
| Multi-select value with several entries | No default; note | `UNVERIFIED`: ambiguous |
| Property team disagrees with the project's team | Tell your human partner; record the project's team | `WARN` |
| Project on several teams | Ask which; property's team is the default when among them | `PASS` when the contract's team is among them |
| Contract team not among the project's teams | Migration proposes the Team line rewrite | `FAIL` |
| Declared extra archived, missing, or on another team | Not offered at setup | `FAIL` |

## Review against fundamentals and the require-project spec

- Config-as-flag: no session-start read is added. The derived team and declared extras are recorded in the contract; the property is read only by the three explicitly invoked skills. Holds.
- Source of truth: Linear stays authoritative for where an issue sits; the session reports the project it reads, and never moves an issue. Holds.
- Entity mapping and retirement: Documents and maps keep the home project as their container. Holds.
- Access ladder: GitHub reads are an optional side channel with their own degrade rules; Linear access is unchanged. Holds.
- Require-project decisions 1 to 9: one required project, no `none` branches, find-or-create at setup, provisioning at migration, backfill, imports in the project, fatal project failure, legacy configs making no write, spine header repair. None is reopened. Decision 10 (no work-time re-validation) holds; only its implicit project-scoped work rule is superseded. The YAGNI list's "multiple projects per repo" and "per-issue project choice" stay out; "a primary-plus-extras list" is superseded in part, as a declaration only.

## Testing

- `tests/settings-validation-scenarios.md`: cases for a matching team and property, project drift, property drift, no schema, no `gh`, declared extras that resolve, and an archived extra.
- `tests/lifecycle-scenarios.md`: an issue in another project of the same team proceeds and is reported; an issue from another team asks.
- `tests/test_completion_scope_contract.py`: the template's placeholder set.
- README acceptance scenarios: setup in a repo whose organization sets `linear-team`; an audit after a team move; the two work-scope cases.
- Dry runs of the `gh api` commands, with the observed output shapes recorded in `references/settings-validation.md`; GraphQL documents validated against Linear's public schema.

## Out of scope

- Provisioning the property schema or values on GitHub; the plugin never writes to GitHub.
- Any lifecycle change beyond step 3; any change to PR review, release stages, the wayfinder binding, or the spine skills beyond orient-spine's extras line.
- Creating anything in a non-home project, moving issues between projects, or a per-issue choice of project at publish time.
- Updating consuming repositories' installed contracts; `migrate-linear-tracking` is the path.
- Rewriting historical specs or plans beyond the superseded-in-part annotation.
- Possible future direction, not designed here: replacing per-repo projects with a repo label, or any other re-modelling of what a project means.

## Deviations

Departures from the design above, recorded during implementation and review on the PR branch. Each entry names what the spec said, what was built instead, and why.

- **Changed: decision 2, project search.** Spec: find the project "by repo name". Built: a case-insensitive substring search, then a project your human partner names (by name or id) or picks from a team's projects, before creation is offered. Why: review found an exact-name search misses `LegacyCore Lib` for `legacycore` (the Behavior example) and would create a duplicate. Commit 87d7b7f.
- **Changed: decision 3, Team line rewrite.** Spec: proposed "as its own gate item", implicitly declinable. Built: the rewrite is approved or replaced by a different project; with neither, migration stops before any write. Why: Linear keeps an issue in a project only when the issue's team is one of the project's teams, so a contract keeping the old team could not create issues in its project. Commit 87d7b7f.
- **Added: setup step 1a.** Spec: setup step 2 reads the property. Built: a step 1a before step 2 reads it and tells your human partner about a disagreement before any write and before a project is created; step 2 keeps its heading. Why: review asked for the notice before creation, and a separate step keeps the property commit revertible on its own. Commit c7842bc.
- **Changed: migration defaults.** Spec: the property is "the default". Built: for a project to be created or a multi-team project, the adapter's team first, then the property's team, then ask; the property is read before the project search. Why: review found the two defaults conflicted. Commit c7842bc.
- **Added: audit next steps by side.** `Team / repository property` names the stale side from the `Team / project` result; `Extra work projects / team` also reports extras against the project's teams when the team row fails; the `gh` reads check `origin` before the CLI and use `gh auth status --hostname`. Why: simulation found no next step for either side, and a clone with no `origin` and no `gh` came out `UNVERIFIED` instead of `N/A`. Commits c7842bc, c061112.
- **Added: step 3 details.** Step 3 says when an issue is on another team, suggests `validate-linear-settings` when such an issue sits in the home project (a likely team move), accepts an issue in no project, and supersedes older `docs/agents/linear-graphql.md` copies that compare project IDs; the context recipe returns the project name. Why: review and simulation. Commit c061112.
- **Added: a neutral first commit.** Setup step 6 lists each placeholder with its source, the migrate skill names each, and the contract test checks both against the template. Why: each of the three changes then adds its own placeholders on separate lines, so each reverts alone. Commit d001827.
- **Changed: fundamentals placement.** Spec: two sentences in "Config-as-flag". Built: the derivation sentence in its first paragraph, the work-scope sentence after the framework list, and the property sentence after the audit paragraph, all within "Config-as-flag". Why: separate lines keep each commit revertible on its own. Commits 87d7b7f, c7842bc, c061112.
- **Added: second review round.** A final-text simulation and a PR review found ordering and edge gaps, fixed in the same commits: the multi-team question is asked at the confirm gate, and a restarted stage 2 accepts only one of the project's teams (87d7b7f); the property row's next step is keyed on the `Team / project` verdict, a non-`github.com` origin counts as GitHub only when `gh` is signed in to that host, migration reads the property before its project search, and `linear-project` is recorded when a value is observed even if the schema is unreadable (c7842bc); a declared extra off the corrected team is a `WARN` that migration proposes removing, a confirmed other-team issue gets no tracker write, and orientation lists stale-branch extras instead of dropping them (c061112).
- **Added: three follow-up gaps, fixed at your human partner's request after review.** The retrofit map sweep keeps only this repository's maps (home project, or projectless and referenced here), listing other projectless maps for opt-in, because a shared team holds other repositories' maps (f6450ad). After a team move, migration re-checks triage overrides, the Needs Human mapping, release stage statuses, and the scope label on the derived team and proposes remaps, and the audit says its team-scoped rows describe the stale team while `Team / project` fails (6c12fc3). A to-spec parent's `Spec:` permalink must name this repository, and a session that closes the last sub-issue of a parent that is not a to-spec parent names the open parent and asks, never closing it (4f38ad8). These reach beyond the out-of-scope list above (release stages, the lifecycle beyond step 3) at that request.
