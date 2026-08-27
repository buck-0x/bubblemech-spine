# Issue Tracker: Linear

Issues for this repo live in Linear. This file is the tracker contract that `to-tickets`, `triage`, `to-spec`, and `qa` follow; work-time conventions near the end apply to every session that touches these issues.

## Where issues live

- Team: `{{TEAM_KEY}}` (id `{{TEAM_ID}}`)
- Project: `{{PROJECT_NAME}}` (id `{{PROJECT_ID}}`); when both read `none`, this repo tracks at team level: create issues on the team and set a project only when the work clearly belongs to one
- GitHub integration installed: `{{GITHUB_INTEGRATION}}`

Trust these values; do not probe Linear to rediscover them.

## How to talk to Linear

Try in order; never silently drop tracking:

1. Linear MCP tools available in the session: use them.
2. No MCP but `LINEAR_API_KEY` is set: use the GraphQL API via curl. Exact queries and mutations: `docs/agents/linear-graphql.md` (read it before your first call).
3. Neither, or Linear unreachable mid-task: tell your human partner, fall back to local ticket files under `.scratch/<feature-slug>/issues/`, and leave a `SYNC-TODO:` line in your final report so the tickets get uploaded when access returns.

Work is never blocked on Linear availability.

## Triage labels

The five canonical triage roles map to Linear labels of the same name: `needs-triage`, `needs-info`, `ready-for-agent`, `ready-for-human`, `wontfix`. If this team uses different label strings, they are listed here as overrides:

- (no overrides)

## Publishing tickets (to-tickets)

- One Linear issue per ticket, created in dependency order (blockers first) so blocking edges can reference real identifiers.
- Blocking edges are native `blocks` relations: the blocker issue blocks the blocked issue. No relation means the tickets can run in parallel.
- If the source is an existing Linear issue, create each ticket as a sub-issue of it; do not close or modify the parent.
- Every issue gets the `agent` label plus `ready-for-agent` (unless instructed otherwise); self-assign to the authenticated Linear user.
- Long-form specs go in a Linear Document in the project when one is set, linked from the parent issue; never paste a spec into an issue description. With no project, keep the spec in the repo and link a permalink from the parent issue.

## Working conventions (every session)

- **Status flow:** Todo when published; In Progress when work starts. With GitHub integration installed, In Review and Done happen automatically via PR magic words (`Fixes <ID>` per completed issue, `Part of <parent-ID>`); never set them manually. Without it, set states yourself at each transition.
- **Needs Human:** whenever you stop for input (blocker, failed verification, review gate, unclear instruction), set the issue to the Needs Human state AND post a comment stating the exact question.
- **Completion:** one comment per issue at completion: what was done, verification output summary, commit SHAs. Mid-task chatter stays out of Linear. Tick acceptance criteria in the issue description as you go.
- **Trust Linear, not memory:** re-read an issue's status before acting on it; never cache status across a session boundary.
- **Missing provisioning:** if a label from this file is missing at publish time, create it on demand. If the Needs Human state is missing, tell your human partner and offer to re-run `/setup-linear-tracking`; do not invent a substitute state.

<!-- WAYFINDING-SECTION: repos using /wayfinder keep a preserved "Wayfinding operations" section here; see the linear-tracking plugin's references/migrate-retrofit.md -->

## If this file is not enough

If you are doing Linear work this file does not cover, or you notice tracking steps being skipped mid-implementation (statuses not moving, completion comments missing), tell your human partner that this template adapter has hit its limit and suggest building the neutral-core skill specified in the linear-tracking plugin's `references/fundamentals.md` (section: Escalation criteria).
