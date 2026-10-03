# Linear Tracking Fundamentals

Framework-agnostic invariants for agent skill frameworks that track work in Linear. Every framework binding (a template or skill that adapts a specific framework) must honor all nine invariants below.

## Source-of-truth principle

Linear is the source of truth for what work exists and where it stands. The repo holds code; Linear holds work items, their status, and long-form work documents. Link between them; never duplicate content. A work item links to the PR and to any spec document; the PR description remains the authoritative changelog.

## Config-as-flag

A committed per-repo file records the Linear team, project, and workspace settings that cannot be cheaply discovered (for example: whether the Linear GitHub integration is installed). The project is required: one repo binds to exactly one project. The file's presence activates the integration; agents trust the file instead of probing Linear for these settings. Each framework picks its own file:

- mattpocock-skills: `docs/agents/issue-tracker.md`
- superpowers: also `docs/agents/issue-tracker.md`; no superpowers skill reads a Linear config natively, so sessions in superpowers repos read the adapter file directly

Read the config at session start. If it is missing, the integration does not apply.

## Entity mapping

| Concept | Linear entity |
|---|---|
| Container work item (feature, epic, parent ticket) | Parent issue |
| Unit of work (task, ticket, tracer-bullet slice) | Sub-issue of the parent, or standalone issue if there is no container |
| Ordering / dependency edge | `blocks` relation; no relation means parallelizable |
| In-flight long-form document (spec, plan header) | Repo file, linked from issues by permalink, never pasted into them and never copied to a Document while work is in flight; a spec's frozen sections are never edited, and its only mid-flight changes are the header block and the appended `## Deviations` section (adapter template, "Recording deviations") |
| Retired spec (its plan's work is complete) | Linear Document titled `Spec: <feature>` in the project, holding a preface, the frozen spec, and its reconciled `## Deviations` section; indexed by one row in the repo's `docs/agents/design-history.md` ledger whose permalink pins the reconciliation commit; the plan file is deleted, not archived |
| Session or completion report | Comment on the issue |

## Core metadata

- Every agent-created issue gets an `agent` label.
- Agents self-assign to the authenticated Linear user unless config says otherwise.
- **Needs Human**: a custom workflow state (Started category). Flip an issue to it whenever the agent stops for input: blocker, failed verification, review gate, unclear instruction. Always pair the flip with a comment stating the exact question. This state is how stalled work stays visible.
- Trust Linear, not memory: humans move issues too. Re-read an issue's status before acting on it; never cache status across a session boundary.

## No-duplication comments

One comment per work item at completion: what was done, a verification output summary, and commit SHAs. Mid-task chatter stays out of Linear. Checklist progress belongs in the issue description (tick items as steps complete), not in comments.

## Access ladder

Try in order; never silently drop tracking:

1. Linear MCP tools available in the session (tool names contain `Linear` or `linear`): use them.
2. No MCP but `LINEAR_API_KEY` is set: use the GraphQL API via curl. Exact queries and mutations live in the binding's GraphQL reference; read it before the first call.
3. Neither, or Linear unreachable mid-task: tell your human partner, fall back to the framework's file-based tracking for the artifacts, and leave a `SYNC-TODO:` line in your final report so the artifacts get uploaded when access returns.

Work is never blocked on Linear availability.

## GitHub integration rule

When the Linear GitHub integration is installed for the repo (recorded in config), PR magic words drive status: `Fixes <ID>` for each issue the PR completes, `Part of <parent-ID>` for the container. In Review and Done happen automatically via PR events; never set them manually. Without the integration, agents set states themselves at each transition.

## Project spine

Stable framing lives in the repo; current state is derived from the tracker and never written to a file. A committed `docs/agents/spine.md` holds ID-stable statements (purpose and success, constraints and non-goals, architecture, vocabulary, working agreements) that a session reads before it plans or picks up work; an append-only `docs/agents/spine-log.md` holds the rationale for every change. Statements are never renumbered or deleted; a withdrawn one stays in place marked superseded or withdrawn. Amendments happen only at defined events (spec approval, plan retirement, human request), each as its own commit through one writer. The repository default branch is the canonical allocation source: fetch it before assigning IDs or a version, propose a spine-only PR, and require a merge queue with a uniqueness check before merge. If that gate is not active, leave the amendment pending. A session that finds the spine wrong mid-work reports a `SPINE-TODO:` line rather than editing. A short generated excerpt in the repo's always-loaded instructions file carries purpose and constraints; the full picture, including what is in flight and which In Progress issues have a live branch behind them, comes from an orientation step that queries the tracker and git each time.

## Escalation criteria

A template binding (conventions carried in a config file the framework's skills read) is the default. Escalate to a neutral-core skill binding when any of these appear:

- Status transitions, Needs Human flips, or completion comments are being skipped during implementation sessions because the config file was not in context.
- Skills outside the framework's tracker-aware set are doing Linear work with no conventions applied.
- The human finds themselves repeating Linear instructions across sessions.

### Shape of the neutral-core skill (specified, not built)

A single framework-agnostic `linear-tracking` SKILL.md that auto-triggers on the presence of the repo's Linear config file. It carries the nine invariants in this document as agent instructions, plus one binding table per framework mapping that framework's vocabulary onto the entity mapping:

| Framework term | Fundamentals term |
|---|---|
| superpowers: feature / plan task | container work item / unit of work |
| mattpocock-skills: source parent ticket / ticket (tracer bullet) | container work item / unit of work |
| mattpocock-skills: blocking edge | `blocks` relation |
| mattpocock-skills: triage role label | Linear label of the same name |

Implementing it later should be mechanical: copy the invariants, add the binding table, write the trigger description.
