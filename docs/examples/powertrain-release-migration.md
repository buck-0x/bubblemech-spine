# Powertrain release-tracking migration plan

A proposal for a repository shaped like `docs/examples/issue-tracker.powertrain.md`; identifiers are illustrative. Nothing here has been applied: no issue, status, label, or automation was changed while preparing it. The run that applies it is `/migrate-linear-tracking` in the Powertrain repository, which writes nothing until the manifest is approved line by line, and it is idempotent: a second run with the section present and the states and label existing proposes nothing.

## Decisions required before the run

1. **`Ready` status.** The team already has a started-category `Ready` state. If it means "merged and awaiting deployment", map Ready for Dev to it and create nothing; otherwise create `Ready for Dev` in the unstarted category and leave `Ready` alone. The plugin never renames or repurposes it silently.
2. **Release owner.** Who owns the next release action on a release-scope issue when nobody else is assigned. Proposed: the repository's release owner, named as a Linear user.
3. **Production authorization.** Whether a production deployment needs a recorded authorization and from whom. Proposed: the release owner, recorded on the issue before the deployment.
4. **Which open issues take the label.** Proposed, each as its own opt-in with its release target: `PWR-192` (target Dev Acceptance), `PWR-194` and `PWR-195` (target Done); each gets a `## Release evidence` block appended for that target. `PWR-186` stays implementation scope as the container, unless the user prefers it to be the release-scope feature parent and the release sub-issues to be folded in. No closed issue is labeled; `PWR-201` stays Done.
5. **Release obligation for PWR-201.** Which open release issue carries the deployment and client-verification work still outstanding for it. If none exists, migration does not create one (its lanes import files and backfill labels only); the user, or a session asked to, publishes one release-scope issue under the contract's publishing rules with an evidence block whose Ready for Dev line cites PWR-201's merged PRs, and relates it to `PWR-201`. Until then orientation cannot show the obligation.

## Exact Linear changes the run would propose

| Change | Where | Idempotency check |
|---|---|---|
| Create states `Dev Acceptance`, `Ready for Production`, `Production Acceptance` (started) and, per decision 1, `Ready for Dev` (unstarted) | Team PWR > Issue statuses | skip each that exists by name and category |
| Create label `scope:release` | Team PWR > Labels | skip if an active label of that name exists on the team or workspace |
| Add `scope:release` to each approved open issue from decision 4; append a `## Release evidence` block listing its target's stages, none ticked | Each issue, additive edit after a fresh re-read | skip the label when present and the block when present |

No status is renamed, no issue changes state, no Done issue is reopened or relabeled, and no automation is touched.

## Team settings a human must verify or change

Read-only inspection is part of the run; the changes themselves are made in Linear by a workspace or team admin.

| Setting | Required value | Where |
|---|---|---|
| Parent auto-close | off | Settings > Team PWR > Workflow > Parent auto-close |
| Sub-issue auto-close | off | Settings > Team PWR > Workflow > Sub-issue auto-close |
| Inactivity auto-close | off (`autoClosePeriod` null) | Settings > Team PWR > Workflow > Auto-close |
| Pull request and commit automations | no event (draft, open, review, mergeable, merge) on any target branch lands in a mapped stage status; on a one-row path, merge to Done stays | Settings > Team PWR > Workflows & automations > Pull request and commit automations |
| Release automations (if Linear Releases is used) | none moves issues to Done or a stage; the contract's evidence is the gate | Settings > Team PWR > Workflows & automations > Release automations |

Run `/validate-linear-settings` after the migration commit to confirm the first four with GraphQL evidence; the last is a manual check because the inspected schema exposes no read field.

## GitHub changes

None required. PR descriptions change by convention only: implementation PRs keep `Fixes <sub-issue>`, use `Part of <parent>` only for implementation-scope parents, and reference release-scope issues with `Related to <ID>`. No workflow, branch rule, or app permission changes.

## Repository changes

One commit, `chore: migrate existing tracking into Linear`, carrying the `## Completion scope and release stages` section inserted before `## PR review` in `docs/agents/issue-tracker.md` with the approved mapping, owner, and authorization values, plus a refreshed `docs/agents/linear-graphql.md` only if that separate item is approved.

## What the run cannot establish

Whether shared-dev or production deployments happened, whether anyone accepted them, and who is authorized: those are recorded on the release issues by the people who did them, with links, and never inferred from merged PRs, green runs, or statuses.
