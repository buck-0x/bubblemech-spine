# linear-tracking

Track agent work in Linear from any skill framework. This plugin extracts the transferable fundamentals of the superpowers `linear-workflow` skill and ships a template-driven adapter for [mattpocock-skills](https://github.com/mattpocock/skills).

## What's inside

| Path | What it is |
|---|---|
| `references/fundamentals.md` | The framework-agnostic invariants any Linear binding must honor, plus the escalation criteria and the specified (unbuilt) neutral-core skill |
| `references/graphql.md` | GraphQL recipes for sessions without Linear MCP tools |
| `templates/issue-tracker.linear.md` | The Linear tracker contract, in the `docs/agents/issue-tracker.md` role that mattpocock-skills' tracker-aware skills read |
| `skills/setup-linear-tracking/` | The setup skill: provisions Linear, instantiates the template into a repo |
| `skills/migrate-linear-tracking/` | The migration skill: inventories existing tracking (hand-rolled Linear adapters, superpowers plans/specs, `.scratch` tickets) and brings approved work into Linear |
| `references/migrate-retrofit.md` | Retrofit lane: upgrading hand-rolled Linear adapter files, wayfinder preserved |
| `references/migrate-superpowers.md` | Import lane: superpowers specs/plans, including the `.superpowers/linear.yml` it emits |
| `references/migrate-scratch.md` | Import lane: mattpocock `.scratch` ticket files |

## How it works

mattpocock-skills' designed extension point is `docs/agents/issue-tracker.md`: its `to-tickets`, `triage`, `to-spec`, and `qa` skills read that file and follow it. This plugin's setup skill writes a Linear-flavored version of that file, so no upstream changes and no behavior patching are needed. The template carries the core conventions (entity mapping, `blocks` edges, `agent` label, Needs Human state, completion comments, access ladder) and ends with a self-diagnosis escape hatch that flags when the template approach has hit its limit.

## Install

Install the plugin in your harness (for Claude Code: add this directory as a plugin, or install from your marketplace). Then, in a repo that uses mattpocock-skills, run:

```
/setup-linear-tracking
```

Prerequisite: Linear MCP tools in the session, or `LINEAR_API_KEY` exported.

## Migrating existing work

In a repo that already tracks work somewhere (a hand-rolled Linear `issue-tracker.md`, superpowers plan/spec files, or `.scratch` ticket files), run:

```
/migrate-linear-tracking
```

The skill inventories what it finds and writes nothing until you approve the manifest: per-plan import scope, per-issue retrofit changes, and flagged items (tracker switches, MCP-only rule replacements) are all confirmed explicitly. Re-running is safe; provenance markers on both sides prevent duplicates.

## Acceptance test

Run in a scratch repo with mattpocock-skills installed:

1. Run `/setup-linear-tracking`. Verify `docs/agents/issue-tracker.md` exists with real team/project identifiers (no `{{...}}` tokens left), `docs/agents/linear-graphql.md` exists, and the `agent` + triage labels and the Needs Human state exist in Linear.
2. Run `/to-tickets` on a small plan. Verify in Linear: one issue per ticket, created in dependency order, native `blocks` relations for the edges, `agent` + `ready-for-agent` labels, correct parent linkage if the source was an existing issue.
3. Simulate a stop-and-ask moment during work on one issue. Verify the issue lands in Needs Human with a comment stating the exact question.

Migration acceptance (see the spec for full detail):

4. Retrofit: in a repo with a hand-rolled Linear adapter and a wayfinder map, run `/migrate-linear-tracking`. Verify the merged `issue-tracker.md` preserves the Wayfinding section verbatim, provisioning gaps were filled or mapped, the MCP-only override was flagged at confirm, and backfill touched only approved issues (labels only on claimed tickets, closed issues skipped).
5. Import: in a repo with one superpowers plan (one partially-checked task) and one `.scratch` ticket set with blocking edges, run `/migrate-linear-tracking`. Verify structure, edge direction, provenance lines, source annotations, Done-state creation for opted-in completed items, and that a second run proposes nothing.
6. superpowers config: in a superpowers-only repo, verify the emitted `.superpowers/linear.yml` matches linear-workflow's documented schema (team, project, github_integration, estimation) and that a superpowers session with the file present activates Linear tracking.

## Escalation path

If tracking steps get skipped mid-implementation or sessions keep needing Linear instructions repeated, the template approach has hit its limit. Build the neutral-core skill specified in `references/fundamentals.md` (section: Escalation criteria); the template's final section tells agents to suggest exactly this.

## Out of scope

Cross-repo product projects, cycles, estimates, stage labels, bulk import from GitHub/GitLab trackers, and two-way sync after migration. See `docs/specs/2026-08-24-linear-tracking-plugin-design.md`.
