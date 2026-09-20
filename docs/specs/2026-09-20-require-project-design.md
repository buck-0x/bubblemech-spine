# Require a Linear Project: Retiring Team-Level Tracking

**Date:** 2026-09-20
**Status:** Approved for planning

## Problem

`docs/specs/2026-08-27-migrate-linear-tracking-design.md` (decision 5) made the Linear project optional so that powertrain, which tracked on its team with a hand-rolled adapter and no project, could be retrofitted without restructuring. Every feature since has had to grow a second branch for the no-project case: retired specs fall back to a ledger permalink instead of a Linear Document; the design-history ledger's Document column can read `none`; the wayfinder map sits on the team instead of in a project; setup-spine skips the project description as an introspection source and skips the back-link; orient-spine scopes its open-parent-issues query differently and omits the project-update line. Nine live files carry a `none` guard, each a code path that exists only to serve one migration convenience.

The convenience is no longer worth its cost. A repo tracked in Linear has one project, and the tools that track it assume one.

## Decisions

1. **Exactly one project per repo, always.** The tracker config's project name and id are required values. `none` is no longer a valid reading; a config that still carries it predates this rule and must be migrated. No list of projects, no optional extras: one repo, one project.
2. **Setup finds or creates; there is no third option.** `setup-linear-tracking` step 2 lists the team's projects, picks the one for this repo, or offers to create one named after the repo. Creation still needs a yes from the human, as today. If the human declines both, setup stops without writing files, the same way it stops when Linear access fails.
3. **Migration provisions a project when the adapter has none.** The retrofit lane's inventory step, which already validates the named team, labels, states, and project against live Linear, gains one case: when the adapter names no project, or names one that no longer exists, the manifest proposes creating one named after the repo (or reusing an existing project the human names). The merged adapter file always carries real project values.
4. **Backfill moves repo-reachable issues into the project.** The retrofit's existing per-issue backfill, gated at the confirm gate and restricted to the repo-reachable candidate set (wayfinder maps, their sub-issues, issues referenced in repo files), gains one proposed change per candidate: set the project on any issue that lacks one. This stays additive (a project is only ever set, never changed or cleared) and never sweeps the team, matching decision 7 of the migration design.
5. **Every downstream `none` branch is deleted, not deprecated.** Retirement always creates the Linear Document; the ledger's Document column always holds a URL; the wayfinder map always lives in the project; setup-spine always reads the project description and always offers the back-link; orient-spine always scopes to the project and always attempts the project-update line. Only the Linear-unreachable guards remain.
6. **Trust-the-config is unchanged.** No skill re-validates the project against Linear at work time. The retrofit lane's live validation remains the single exception, because migration is the moment the config is suspect.

## Architecture

Changed files in the plugin:

- `templates/issue-tracker.linear.md`: the project line under "Where issues live" drops the team-level clause and gains: both values are required; a config reading `none` predates this rule and is migrated by `/migrate-linear-tracking` before any issue is created. The ledger description under "Retiring specs and plans" drops the `(or none ...)` parenthetical.
- `references/fundamentals.md`: "Config-as-flag" drops "A project is optional; team-level tracking is legitimate, and the config records `none` in that case." The retired-spec row of the entity mapping drops the ledger-permalink fallback.
- `skills/setup-linear-tracking/SKILL.md`: step 2 loses the `none` option and gains the stop rule from decision 2; step 6 loses the team-level substitution sentence.
- `references/migrate-retrofit.md`: inventory step 1 gains the project-provisioning proposal (decision 3); the merge skeleton always fills real project values; the Backfill section gains the set-project rule (decision 4).
- `templates/wayfinding-section.linear.md`: the map rule drops "(on the team directly when project is `none`)".
- `skills/setup-spine/SKILL.md`: the introspection table's project row drops "project is `none` or"; step 6 drops "the project is not `none` and".
- `skills/orient-spine/SKILL.md`: "Open parent issues" reads "in the project"; "Latest project update" drops the `none` condition.
- `README.md`: acceptance test 5 extended; test 17 added (see Testing).
- `docs/specs/2026-08-27-migrate-linear-tracking-design.md`: Status annotated superseded-in-part by this spec (decision 5: project is required; the retrofit lane provisions one).
- `docs/specs/2026-09-14-spec-deviations-design.md`: Status annotated superseded-in-part by this spec (decision 8's last sentence and the ordering guarantees' final clause: the `none`-project case no longer exists).
- `docs/specs/2026-09-20-project-spine-design.md`: Status annotated superseded-in-part by this spec (decision 5: the Linear side is skipped only when Linear is unreachable).

Historical plan files under `docs/plans/` are left as written. The `references/graphql.md` recipes already take a project id and need no change.

## Migration behavior for a team-level repo

A repo whose adapter reads `none` for both project values is the only kind of repo this change affects at runtime. Its path:

1. A session reads the config, sees `none`, and does not create issues; the template line tells it to run `/migrate-linear-tracking` first.
2. The retrofit lane detects the adapter (already conformant, so file merge is skipped), and inventory step 1 finds the project gap. The manifest proposes: create project `<repo name>` on the team, or reuse a project the human names.
3. Backfill proposals list every repo-reachable open issue lacking a project, each with "set project". Closed issues follow the existing default-skip-with-opt-in rule.
4. On confirm, provisioning creates the project, the adapter's project line is rewritten with real values, and each approved issue gets the project set. Re-reading each issue immediately before writing still applies.
5. The migration commit lands as today. Re-running is idempotent: the project exists, the config is real, and no candidate lacks a project.

## Error handling

- **Human declines both finding and creating a project at setup:** stop; write nothing; say that tracking cannot activate without a project.
- **Project creation fails mid-migration (permissions, API error):** stop before any backfill write; the adapter file is not rewritten; report the failure. Nothing partial is committed because provisioning precedes both the file rewrite and backfill.
- **Config still reads `none` at work time:** the template tells the session to migrate first. This is the only new instruction agents see in a legacy repo.
- **Project named in the config was deleted in Linear:** unchanged from today; the retrofit lane's live validation flags it, and go-forward skills trust the config until then.

## Testing

Extends the README acceptance scenarios:

- **Test 1 (setup)** is already satisfied by the new wording; its check for real project identifiers now has no `none` escape.
- **Test 5 (retrofit) gains:** start from an adapter that names a team but no project. Verify the manifest proposes creating a project named after the repo, the merged `issue-tracker.md` carries the real project name and id, and every approved repo-reachable open issue has the project set afterward. Verify no issue outside the candidate set was touched.
- **Test 17, new:** in a scratch repo, hand-write an adapter with `none` for both project values and ask a session to run `/to-tickets`. Verify it creates no issues and tells you to run `/migrate-linear-tracking`. Then run the migration and re-run `/to-tickets`; verify the issues land in the new project.

## Out of scope (YAGNI)

- Multiple projects per repo, a primary-plus-extras list, or any per-issue project choice.
- Cross-repo product projects (still out of scope per the original design).
- Rewriting historical plan files or earlier specs beyond the superseded-in-part annotations.
- Re-validating the project against Linear at work time.
