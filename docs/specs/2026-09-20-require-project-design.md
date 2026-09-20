# Require a Linear Project: Retiring Team-Level Tracking

**Date:** 2026-09-20
**Status:** Approved for planning

## Problem

`docs/specs/2026-08-27-migrate-linear-tracking-design.md` (decision 5) made the Linear project optional so that powertrain, which tracked on its team with a hand-rolled adapter and no project, could be retrofitted without restructuring. Every feature since has had to grow a second branch for the no-project case: retired specs fall back to a ledger permalink instead of a Linear Document; the design-history ledger's Document column can read `none`; the wayfinder map sits on the team instead of in a project; setup-spine writes `none` into the spine header, skips the project description as an introspection source, and skips the back-link; orient-spine scopes its open-parent-issues query conditionally and omits the project-update line; the superpowers import lane repeats the rule; a GraphQL recipe filters by project only "when the config names one". Each is a code path that exists only to serve one migration convenience.

The convenience is no longer worth its cost. A repo tracked in Linear has one project, and the tools that track it assume one.

## Decisions

1. **Exactly one project per repo, always.** The tracker config's project name and id are required values. `none` is no longer a valid reading; a config that still carries it predates this rule and must be migrated. No list of projects, no optional extras: one repo, one project.
2. **Setup finds or creates; there is no third option.** `setup-linear-tracking` step 2 lists the team's projects, picks the one for this repo, or offers to create one named after the repo. Creation still needs a yes from the human, as today. If the human declines both, setup stops without writing files, the same way it stops when Linear access fails. A project created in step 2 and then orphaned by a later abort is left in place and named in the report; setup is not atomic and does not claim to be.
3. **Migration provisions a project when the adapter has none.** The retrofit lane's inventory step, which already validates the adapter's team, labels, states, and project against live Linear, gains one trigger: the adapter has no project line, its project line reads `none`, or it names a project that live validation cannot find or finds archived. On that trigger, inventory first looks for an existing project on the team named after the repo; if one exists the manifest proposes reusing it, otherwise it proposes creating `<repo name>`. The confirm gate lets the human substitute any existing project id in place of either proposal. The merged adapter file always carries real project values.
4. **Backfill moves repo-reachable issues into the project.** The retrofit's existing per-issue backfill, gated at the confirm gate and restricted to the repo-reachable candidate set (wayfinder maps, their sub-issues, issues referenced in repo files), gains a second proposed change per open candidate: set the project on any issue that has none. This applies to every open candidate regardless of who created it, because repo-reachability is what makes it this repo's issue. It is additive: a project is only ever set on an issue that lacks one, never changed or cleared, so issues sitting in an archived project are left where they are and named in the report. It never sweeps the team, matching decision 7 of the migration design.
5. **Imports create issues in the project.** Both import lanes (superpowers artifacts, `.scratch` tickets) pass the configured project id on every issue they create. This was implied by the GraphQL create recipe and is now stated.
6. **Project creation is fatal when it fails; other provisioning stays non-fatal.** The migration's execute stage provisions the project before it rewrites the config, imports, or backfills. If the approved creation or reuse fails, execution stops there: nothing that needs a project runs, no file is rewritten, and the report says why. Label and state provisioning failures keep their existing non-fatal treatment.
7. **Every downstream `none` branch is deleted, not deprecated.** Retirement always creates the Linear Document; the ledger's Document column always holds a URL; the wayfinder map always lives in the project; setup-spine always fills the spine header's project URL, always reads the project description, and always offers the back-link; orient-spine always scopes to the project and always attempts the project-update line; the open-parent-issues recipe always filters by project. Only the Linear-unreachable guards remain.
8. **A legacy config makes no Linear write of any kind.** The template's project line tells a session that reads `none` to stop before any Linear write (issue creation, comment, Document, map, backfill) and tell its human partner to run `/migrate-linear-tracking`; the session cannot run that skill itself because it is not model-invocable. `orient-spine`, which is read-only, keeps one deliberate reading of `none`: it queues the warning `tracker config predates the project rule; run /migrate-linear-tracking` and prints the volatile parts as `unavailable`, exactly as it does when Linear is unreachable. That is the only `none` reading left in the plugin, and it exists to point at the migration rather than to serve the old model.
9. **A migrated repo's spine header is repaired through amend-spine.** A legacy repo that ratified a spine while its project read `none` carries `Linear project: none` in its spine header and never had the back-link offered. After the migration commit, when `docs/agents/spine.md` reads `Linear project: none`, the migration skill offers to run `amend-spine` (trigger `human request`, patch bump) to fill the URL, and offers the project-description back-link per setup-spine step 6. Declined or unreachable: `SYNC-TODO: fill Linear project URL in spine header` in the report. Migration never edits the spine directly.
10. **Trust-the-config is unchanged.** No skill re-validates the project against Linear at work time. The retrofit lane's live validation remains the single exception, because migration is the moment the config is suspect.

## Architecture

Changed files in the plugin, with the exact sites:

- `templates/issue-tracker.linear.md`: the project line under "Where issues live" drops the team-level clause and gains the decision 8 rule (required values; `none` means stop before any Linear write and ask your human partner to run `/migrate-linear-tracking`). Under "Retiring specs and plans": step 3 drops "When project is `none`, skip the Document; the ledger's commit-pinned permalink is the archive."; the ordering paragraph drops ", including when project is `none`"; the ledger description drops "(or `none`, when the repo tracks without a project)".
- `references/fundamentals.md`: "Config-as-flag" drops "A project is optional; team-level tracking is legitimate, and the config records `none` in that case." The retired-spec row of the entity mapping drops "(or the ledger's commit-pinned permalink when the repo tracks without a project)".
- `skills/setup-linear-tracking/SKILL.md`: step 2 loses the `none` option and gains the stop rule and orphan note from decision 2; step 6 loses "for a team-level repo, substitute `none` for both project placeholders".
- `references/migrate-retrofit.md`: Detection gains a rule for an already-conformant adapter whose project line reads `none`: its project line is proposed as a one-line rewrite with the provisioned values, mirroring the spine-marker rule. Inventory step 1 gains the decision 3 trigger, the existing-project lookup, and the create-or-reuse proposal. Inventory step 3 becomes "Propose one or two exact changes per candidate": the `agent` label per the existing heuristic, and set project when the issue has none; its claimed-ticket sentence becomes "propose labels and project only; never assignees or states". The merge skeleton drops "or `none` for both when the repo tracks at team level". Backfill gains the set-project rule from decision 4, including the archived-project note.
- `references/migrate-superpowers.md`: drops the bullet "A project is optional here as everywhere: ..."; its issue-creation rules state that every created issue carries the configured project id (decision 5).
- `references/migrate-scratch.md`: issue-creation rules state the configured project id (decision 5).
- `skills/migrate-linear-tracking/SKILL.md`: the manifest's Retrofit bullet reads "one or two exact proposed changes per open issue" and gains the project proposal (create `<repo name>` or reuse an existing project); the Confirm section gains a line for it, allowing substitution of an existing project id; Execute step 1 (Provision) creates or confirms the approved project first and stops the run on failure per decision 6; Execute step 3 (Import) states that issues are created in the project; Execute step 7 gains the decision 9 spine-header repair offer; the Report section names project-creation failure as fatal alongside the existing non-fatal list.
- `templates/wayfinding-section.linear.md`: the map rule drops "(on the team directly when project is `none`)".
- `skills/setup-spine/SKILL.md`: step 4.1's `{{LINEAR_PROJECT_URL}}` substitution drops "the project is `none` or", keeping the Linear-unreachable half and its `SYNC-TODO`; the introspection table's project row drops "project is `none` or"; step 6 drops "the project is not `none` and".
- `skills/orient-spine/SKILL.md`: step 1 gains the decision 8 legacy-config warning; "Open parent issues" reads "in the project"; "Latest project update" drops the `none` condition.
- `references/graphql.md`: the open-parent-issues recipe drops "when the config names one" and always filters client-side by the configured project id; a `projectCreate` mutation recipe (input: `teamIds`, `name`) is added under provisioning, since setup and migration both create projects on the GraphQL rung; the `issueUpdate` recipe shows `projectId` alongside `stateId` and `description`, for the backfill.
- `README.md`: acceptance test 5 extended (its "labels only on claimed tickets" becomes "labels and project only on claimed tickets"); test 17 added (see Testing).
- `docs/specs/2026-08-27-migrate-linear-tracking-design.md`: Status annotated superseded-in-part by this spec (decision 5: project is required and the retrofit lane provisions one; the Architecture comments "project optional" and "note project-optionality"; the Retrofit merge bullet's "project-or-none"; the Error Handling item on provisioning permission failures, which project creation no longer follows).
- `docs/specs/2026-09-14-spec-deviations-design.md`: Status annotated superseded-in-part by this spec (decision 8's last sentence and the ordering guarantees' final clause: the `none`-project case no longer exists).
- `docs/specs/2026-09-20-project-spine-design.md`: Status annotated superseded-in-part by this spec (decision 5: the Linear side is skipped only when Linear is unreachable).

Historical plan files under `docs/plans/` are left as written.

## Migration behavior for a team-level repo

A repo whose adapter has no project, reads `none`, or names a missing or archived project is the only kind of repo this change affects at runtime. Its path:

1. A session reads the config, sees `none`, and makes no Linear write; the template line tells it to ask its human partner to run `/migrate-linear-tracking`. `orient-spine` still runs, with the legacy-config warning and volatile parts `unavailable`.
2. The retrofit lane detects the adapter. A hand-rolled adapter goes through the merge skeleton; an already-conformant adapter gets its project line proposed as a one-line rewrite. Inventory step 1 fires the decision 3 trigger, looks for an existing project named after the repo, and the manifest proposes reuse or creation.
3. Backfill proposals list every repo-reachable open issue lacking a project, each with "set project", alongside any `agent`-label proposal. Closed issues follow the existing default-skip-with-opt-in rule.
4. At the confirm gate the human approves the project proposal (or substitutes an existing project id) and each per-issue change.
5. Execute: the project is created or confirmed first; on failure the run stops per decision 6. Then the adapter's project line is rewritten with real values, imports (if any) create their issues in the project, and each approved issue gets the project set, re-reading each immediately before writing.
6. The migration commit lands as today. Then, if `docs/agents/spine.md` reads `Linear project: none`, the decision 9 repair is offered.
7. Re-running is idempotent. If a previous run crashed after creating the project but before rewriting the config, inventory step 1's existing-project lookup finds `<repo name>` and proposes reuse, not a second creation. Once the config is real, the trigger does not fire; once every candidate has a project, no set-project proposal appears.

## Error handling

- **Human declines both finding and creating a project at setup:** stop; write nothing; say that tracking cannot activate without a project. A project already created in step 2 is left in place and named.
- **Project creation or reuse fails at migration execute:** stop before the config rewrite, imports, and backfill; nothing partial is committed because provisioning precedes all three. Report the failure. Other provisioning failures (labels, states needing admin) stay non-fatal as today.
- **Config reads `none` at work time:** no Linear write; ask the human to migrate. `orient-spine` warns and degrades as when Linear is unreachable.
- **Config names a project that was deleted or archived in Linear:** the retrofit lane's live validation fires the decision 3 trigger and proposes reuse or creation; go-forward skills trust the config until migration runs, as today. Issues already in an archived project are not moved.
- **Two projects named after the repo exist on the team:** inventory lists both in the manifest and proposes neither; the human picks one at the confirm gate.

## Testing

Extends the README acceptance scenarios:

- **Test 1 (setup)** is already satisfied by the new wording; its check for real project identifiers now has no `none` escape.
- **Test 5 (retrofit) gains:** start from a hand-rolled adapter that names a team but no project. Verify the manifest proposes creating a project named after the repo, the merged `issue-tracker.md` carries the real project name and id, every approved repo-reachable open issue has the project set afterward (claimed tickets included, with no assignee or state change), and no issue outside the candidate set was touched. Re-run and verify no second project proposal appears.
- **Test 17, new:** in a scratch repo, write an adapter in the plugin's template structure with `none` for both project values and a spine whose header reads `Linear project: none`. Ask a session to run `/to-tickets`; verify it creates nothing and asks you to run `/migrate-linear-tracking`. Run `/orient-spine`; verify the legacy-config warning and `unavailable` volatile parts. Run the migration; verify the manifest proposes the project line as a one-line rewrite, the spine repair is offered after the commit, and a re-run of `/to-tickets` lands its issues in the new project.

## Out of scope (YAGNI)

- Multiple projects per repo, a primary-plus-extras list, or any per-issue project choice.
- Cross-repo product projects (still out of scope per the original design).
- Moving issues out of an archived project, or any change to an issue that already has a project.
- Rewriting historical plan files or earlier specs beyond the superseded-in-part annotations.
- Re-validating the project against Linear at work time.
