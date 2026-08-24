# linear-tracking

Track agent work in Linear from any skill framework. This plugin extracts the transferable fundamentals of the superpowers `linear-workflow` skill and ships a template-driven adapter for [mattpocock-skills](https://github.com/mattpocock/skills).

## What's inside

| Path | What it is |
|---|---|
| `references/fundamentals.md` | The framework-agnostic invariants any Linear binding must honor, plus the escalation criteria and the specified (unbuilt) neutral-core skill |
| `references/graphql.md` | GraphQL recipes for sessions without Linear MCP tools |
| `templates/issue-tracker.linear.md` | The Linear tracker contract, in the `docs/agents/issue-tracker.md` role that mattpocock-skills' tracker-aware skills read |
| `skills/setup-linear-tracking/` | The setup skill: provisions Linear, instantiates the template into a repo |

## How it works

mattpocock-skills' designed extension point is `docs/agents/issue-tracker.md`: its `to-tickets`, `triage`, `to-spec`, and `qa` skills read that file and follow it. This plugin's setup skill writes a Linear-flavored version of that file, so no upstream changes and no behavior patching are needed. The template carries the core conventions (entity mapping, `blocks` edges, `agent` label, Needs Human state, completion comments, access ladder) and ends with a self-diagnosis escape hatch that flags when the template approach has hit its limit.

## Install

Install the plugin in your harness (for Claude Code: add this directory as a plugin, or install from your marketplace). Then, in a repo that uses mattpocock-skills, run:

```
/setup-linear-tracking
```

Prerequisite: Linear MCP tools in the session, or `LINEAR_API_KEY` exported.

## Acceptance test

Run in a scratch repo with mattpocock-skills installed:

1. Run `/setup-linear-tracking`. Verify `docs/agents/issue-tracker.md` exists with real team/project identifiers (no `{{...}}` tokens left), `docs/agents/linear-graphql.md` exists, and the `agent` + triage labels and the Needs Human state exist in Linear.
2. Run `/to-tickets` on a small plan. Verify in Linear: one issue per ticket, created in dependency order, native `blocks` relations for the edges, `agent` + `ready-for-agent` labels, correct parent linkage if the source was an existing issue.
3. Simulate a stop-and-ask moment during work on one issue. Verify the issue lands in Needs Human with a comment stating the exact question.

## Escalation path

If tracking steps get skipped mid-implementation or sessions keep needing Linear instructions repeated, the template approach has hit its limit. Build the neutral-core skill specified in `references/fundamentals.md` (section: Escalation criteria); the template's final section tells agents to suggest exactly this.

## Out of scope

Migration of existing tickets, cross-repo product projects, cycles, estimates, and stage labels. See `docs/specs/2026-08-24-linear-tracking-plugin-design.md`.
