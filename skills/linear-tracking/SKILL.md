---
name: linear-tracking
description: "Use when starting, pausing for input, resuming, or completing implementation work in a repository whose docs/agents/issue-tracker.md names Linear, including PR review feedback, pending automated reviews, context loss, or a tracking write failure. Applies with any planning or coding framework."
---

# Linear Tracking

Apply the repository's tracker contract throughout work. Linear holds current work state; the contract holds repository settings and workflow exceptions. This skill complements the planning or implementation skill already in use.

**Announce at start:** "Using the linear-tracking skill to track this work in Linear."

## Establish context

1. Read `docs/agents/issue-tracker.md`. If absent or naming another tracker, this skill does not apply; make no Linear writes and continue the requested work. Setup and migration remain explicit user actions.
2. Read the plugin's `references/fundamentals.md` (two directories up from this skill). Apply its invariants through the contract, including configured label/state mappings and Wayfinding operations. A missing, `none`, or unexpanded team/project value prevents all Linear writes and retirement: report the invalid config and suggest `migrate-linear-tracking`; continue safe local work with `SYNC-TODO`.
3. Identify the issue from the user's request, current branch identifier, or explicit plan linkage; verify it belongs to the configured team and project. If ambiguous or outside that scope, ask which issue applies before tracker writes. Do not create an issue just to manufacture a match. Read the spine and use `orient-spine` when `docs/agents/spine.md` exists; no spine is required.
4. Use the contract's access ladder. With GraphQL, read `docs/agents/linear-graphql.md`; the plugin's `references/graphql.md`, section "Lifecycle reads", supplies missing read recipes in older copies. Report a stale copy without overwriting it. Never substitute a different access policy for an explicit repository restriction.

## At each boundary

Re-read the issue immediately before writes: state, assignee, description, incoming blockers, and relevant comments. Paginate connections until the decision is supported; a partial result cannot establish that a blocker or prior comment is absent. Resolve configured workflow names to this team's state IDs; update only intended fields and preserve other labels, description content, and assignments.

| Boundary | Required action |
|---|---|
| Start work | Check incoming `blocks` relations. Follow the contract's blocker rules (by default a blocker is closed when completed or canceled). If blocked, resolve the dependency or choose authorized unblocked work; do not claim readiness. For an open, unblocked issue, first establish that you may work it: preserve another person's assignment and ask before taking over. Once ownership is settled, self-assign if unassigned unless config says otherwise, then set In Progress. Use an issue-bearing branch per the contract. |
| Stop for input | For your active open issue, set the mapped Needs Human state and post the exact question. Read comments first; reuse an existing comment for the same unresolved question. Keep the assignment. If the state is missing, report it and suggest setup; record the question without inventing a substitute state. |
| Resume or recover context | Read fresh state and the human's response before acting. A Needs Human issue resumes only when its question is answered; recheck blockers and ownership before moving to In Progress. Preserve a human's cancellation, reassignment, or move to review: report the change and clarify the next action instead of resetting it. |
| Finish implementation | Verify acceptance criteria and record deviations per the contract. Re-read the issue description before ticking only completed criteria. Inspect existing completion comments before posting the one summary described below. Apply the contract's completion route: PR magic words with GitHub integration, manual transitions without it. |

These ownership and terminal-state guards also qualify older contracts that say "whenever you stop for input": that wording is not permission to reopen or take someone else's issue. Completed or canceled work is not new work to start or resume. Do not reopen it or move it to Needs Human merely to ask about it. At finish, an issue already completed by the expected PR can receive its missing completion summary; a cancellation or unexpected human change requires reconciliation first. Being assigned to the authenticated user is not proof another agent session is idle; resolve evidence of an active claim before overlapping work.

## PR review

At PR submission, when resuming review or addressing its feedback, and before PR-backed completion, read the plugin's `references/pr-review.md` (two directories up). It defines how to discover required Actions reviews, collect evidence for the current revision, handle findings, and check again after fixes. Apply it alongside the contract even when an older contract lacks a PR review section; preserve explicit repository review policies.

## Finish once

At the end of verified implementation, the completion comment contains what changed, actual verification results, commit SHAs (or explicitly that there are no commits), and any deviation pointer. If review remains, say "implementation complete; review pending" in that summary and revise the same summary when review changes the result; it does not declare the issue Done. Compare existing comments against this issue's work, commits/PR, and verification before writing. Reuse a matching summary; if it needs correction, update your existing summary when supported and authorized, preserving other authors' comments. If it cannot be safely updated, report the outstanding correction with `SYNC-TODO` rather than posting a second completion summary. A new commit alone is not permission to add a second summary.

With GitHub integration, ensure the PR description contains `Fixes <ID>` for each issue it completes and `Part of <parent-ID>` for the container (`Fixes <parent-ID>` when it completes a to-spec parent's last open sub-issue, per the contract); never set In Review or Done manually for PR-driven work. The one exception is the contract's to-spec parent, set Done by hand when it is still open after its last sub-issue closed and no PR remains to close it. If the integration setting is missing or unclear, ask before choosing a completion route. Without integration, ordinary submitted review uses the configured review state; a stop for a specific human answer or approval uses Needs Human instead and includes the exact question. Done requires all completion criteria, including required review. Report pending review as pending, not Done. Apply Wayfinding operations instead for decision tickets: claim by assignment, resolve by answer and manual closure even with integration, and update the map. Read the map before appending and reuse an existing pointer for the same resolved ticket on retries. The answer serves as the completion comment; do not append a redundant implementation summary.

A to-spec parent, exactly as the contract's "Publishing specs (to-spec)" section defines it, closes with its last open sub-issue; when you find one still open after every sub-issue closed, apply the contract's "Publishing specs (to-spec)" closing rule. When a plan's parent or a to-spec parent is Done and all children are closed, follow the contract's "Retiring specs and plans" and Spine sections. Keep their reconciliation, amendment, archival, and deletion order; do not reproduce that procedure here.

## Failure and recovery

Tracking failure does not block safe implementation. Tell the user what failed; keep pending artifacts under the contract's local fallback path, recording the issue identifier, intended operation, evidence, and whether the write outcome is unknown. Include actionable `SYNC-TODO:` lines in the final report. Preserve spec and plan files while archival is unavailable. Human input and unresolved dependencies can still block the affected work.

After a timeout or reconnect, read Linear before retrying. Reuse an existing matching comment or already-applied state change. Retry only an operation confirmed still necessary and consistent with current human changes; do not replay the old sequence of state transitions. If reads are incomplete or the outcome remains uncertain, keep the pending operation and report it instead of blindly repeating the mutation. Never report a write as successful without a confirmed result or read-back.

## Framework vocabulary

| Framework term | Tracking concept |
|---|---|
| superpowers feature / plan task | Parent issue / unit-of-work issue |
| mattpocock source parent ticket / tracer-bullet ticket | Parent issue / unit-of-work issue |
| mattpocock `to-spec` spec | Committed `docs/specs/` file linked by permalink from its parent issue |
| mattpocock `implement-spec` integration branch | Branch carrying the parent's identifier; each ticket starts when its implementer starts (a blocker already merged into the integration branch counts as closed, per the contract) and closes by the contract's route (one PR listing every merged ticket and closing the to-spec parent, or manual transitions) |
| Blocking edge / triage role | Native `blocks` relation / configured Linear label |
| Wayfinder map / decision ticket | Map issue / child issue governed by Wayfinding operations |
| Other framework's work item | Existing issue identified and verified through the contract |

Creating or publishing issues uses the contract's mapping, project, `agent` label, and assignment rules; wayfinder children are initially unassigned. Framework choice does not change the lifecycle boundaries above.
