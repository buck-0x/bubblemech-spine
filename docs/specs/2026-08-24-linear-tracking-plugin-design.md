# linear-tracking Plugin: Design

> Correction (2026-08-28): this spec cites a superpowers `linear-workflow` skill and `.superpowers/linear.yml`; later verification against obra/superpowers found neither exists. See docs/specs/2026-08-28-spec-plan-retirement-design.md.

**Date:** 2026-08-24
**Status:** Approved for planning

## Purpose

Extract the transferable fundamentals of the superpowers `linear-workflow` skill into a standalone overlay plugin so that other agent skill frameworks can track work in Linear. The first concrete adapter targets mattpocock-skills. Nothing in this design changes the superpowers repo.

## Background

Two source systems inform this design:

- **superpowers `linear-workflow`** (skills/linear-workflow/SKILL.md in the superpowers repo): a config-file feature flag (`.superpowers/linear.yml`), an entity mapping (spec becomes a Linear Document, feature becomes a parent issue, task becomes a sub-issue, ordering becomes `blocks` relations), metadata rules (statuses, Needs Human, labels, self-assignment), stage playbooks keyed to each pipeline skill, an access ladder (MCP, then GraphQL via `LINEAR_API_KEY`, then file fallback), plus Setup and Migration procedures.
- **mattpocock-skills**: a pluggable tracker concept. Its `setup-matt-pocock-skills` skill writes `docs/agents/issue-tracker.md`, and its `to-tickets`, `triage`, `to-spec`, and `qa` skills read that file and follow it as free-form workflow instructions. Supported trackers today are GitHub, GitLab, and local markdown; Linear is mentioned only in passing. Its work model differs from superpowers: tracer-bullet tickets with blocking edges worked at the frontier, plus a five-role triage label vocabulary; there is no spec/plan/sub-issue pipeline.

The key insight driving the architecture: mattpocock-skills' designed extension point is the `issue-tracker.md` file itself. An adapter can therefore be mostly configuration (a well-crafted template) rather than new skill machinery.

## Decisions Made

1. **Deliverable:** a framework-agnostic fundamentals document plus one worked adapter for mattpocock-skills.
2. **Adapter home:** a standalone overlay plugin in devOS; no fork of mattpocock-skills, no changes to superpowers.
3. **Doc home:** the fundamentals doc lives inside the new plugin so doc and adapter version together.
4. **Adapter depth:** core conventions only. Adopt the transferable fundamentals; skip superpowers-specific machinery (stage labels, T-shirt estimates, cycles, SDD scratch keying) that does not match mattpocock's model.
5. **Architecture:** template-driven by default, with the breakdown points flagged explicitly and a specified (but unbuilt) neutral-core upgrade path.

## Architecture

New directory: `~/devOS/skills/linear-tracking/`

```
linear-tracking/
├── plugin manifest                      # per the current Claude plugin format
├── README.md                            # what it is, install, acceptance test
├── docs/specs/                          # this design and future specs
├── references/
│   ├── fundamentals.md                  # THE extraction: framework-agnostic design
│   └── graphql.md                       # access-ladder recipes
├── templates/
│   └── issue-tracker.linear.md          # the mattpocock docs/agents/issue-tracker.md template
└── skills/
    └── setup-linear-tracking/SKILL.md   # setup skill: writes config, creates labels/states
```

## Components

### 1. `references/fundamentals.md`

The framework-agnostic distillation of `linear-workflow`, organized as invariants any framework binding must honor:

- **Source-of-truth principle.** Linear holds work items and status; the repo holds code. Link between them; never duplicate content.
- **Config-as-flag.** A committed per-repo file records the Linear team, project, and workspace settings that cannot be cheaply discovered (estimation scheme, GitHub integration state). Its presence activates the integration; agents trust it instead of probing Linear. Each framework picks its own file: superpowers uses `.superpowers/linear.yml`; mattpocock-skills uses `docs/agents/issue-tracker.md`.
- **Entity mapping.** Container work item maps to a parent issue; unit of work maps to a sub-issue; ordering maps to `blocks` relations, where the absence of a relation means parallelizable; long-form documents map to Linear Documents, linked from issues rather than pasted into them.
- **Core metadata.** Every agent-created issue gets an `agent` label. Agents self-assign to the authenticated Linear user unless config says otherwise. A **Needs Human** workflow state (Started category) marks every stop for input, always paired with a comment stating the exact question. Trust Linear over session memory: re-read an issue's status before acting on it.
- **No-duplication comments.** One completion comment per work item covering what was done, a verification summary, and commit SHAs. Mid-task chatter stays out of Linear.
- **Access ladder.** In order: Linear MCP tools if present in the session; otherwise GraphQL via curl when `LINEAR_API_KEY` is set; otherwise tell the human, fall back to the framework's file-based tracking, and leave a `SYNC-TODO:` marker so artifacts get uploaded when access returns. Work never blocks on Linear availability, and tracking is never silently dropped.
- **GitHub integration rule.** When the Linear GitHub integration is installed, PR magic words (`Fixes <ID>`, `Part of <ID>`) drive In Review and Done; agents never set those states manually. Without the integration, agents set states themselves at each transition.
- **Escalation criteria.** Named signals that a template binding is insufficient and the neutral-core skill is warranted:
  - Status transitions, Needs Human flips, or completion comments are being skipped during implementation sessions because the config file was not in context.
  - Skills outside the tracker-aware set are doing Linear work with no conventions applied.
  - The user finds themselves repeating Linear instructions across sessions.

  Alongside the criteria, this section specifies the shape of the unbuilt neutral core: a framework-agnostic `linear-tracking` SKILL.md that auto-triggers on the config file, carrying the invariants above, with per-framework binding tables that map each framework's vocabulary (superpowers: spec/plan/task; mattpocock: ticket/blocking edge/triage role) onto the entity mapping. Implementing it later should be mechanical.

### 2. `templates/issue-tracker.linear.md`

A filled-in Linear tracker config in the exact role mattpocock's `docs/agents/issue-tracker.md` plays. Contents:

- Team and project identifiers (placeholders filled by the setup skill).
- The access ladder, with a pointer to the plugin's `references/graphql.md` for exact queries.
- Triage-label mapping: the five canonical roles (`needs-triage`, `needs-info`, `ready-for-agent`, `ready-for-human`, `wontfix`) as Linear labels, with room for overrides.
- How `to-tickets` publishes: one Linear issue per ticket, created in dependency order so blocking edges can reference real identifiers; native `blocks` relations for edges; sub-issues of a parent issue when the source is an existing parent; `ready-for-agent` plus `agent` labels; self-assignment.
- The core conventions from fundamentals that apply at work time: Needs Human plus exact-question comment on every stop, one completion comment per issue, trust Linear over memory, GitHub integration rule.
- **Runtime self-diagnosis escape hatch** (last section): if you are doing Linear work this file does not cover, or you notice tracking steps being skipped mid-implementation, tell your human partner the template adapter has hit its limit and suggest building the neutral-core skill specified in the plugin's fundamentals reference.

### 3. `skills/setup-linear-tracking/SKILL.md`

Mirrors `linear-workflow`'s Setup playbook, adapted for the mattpocock convention. Run once per repo, on request:

1. Verify Linear access via the ladder; list teams and projects; confirm the team with the human; find or create the repo's project.
2. Create missing labels: `agent` plus the five triage-role labels (or the user's overrides).
3. Create the Needs Human workflow state (Started category) if the team lacks it.
4. Confirm whether the Linear GitHub integration is installed for this repo.
5. Instantiate `templates/issue-tracker.linear.md` into `docs/agents/issue-tracker.md` with real identifiers and commit it.

It composes with `setup-matt-pocock-skills` in either order: run after it, this skill replaces the Section A tracker answer; run before it, the existing `issue-tracker.md` is discovered during that skill's exploration step and kept.

### 4. `references/graphql.md`

The access-ladder recipes adapted from `linear-workflow/references/graphql.md`, trimmed to what the template needs: viewer/team/project lookup, label and workflow-state creation, issue and sub-issue creation, `blocks` relations, comments, status updates. Read before the first GraphQL call; not loaded when MCP tools are available.

## Data Flow

1. `/setup-linear-tracking` runs once per repo and writes `docs/agents/issue-tracker.md`.
2. `to-tickets`, `triage`, and `to-spec` read that file by design and publish or manage Linear issues per the template.
3. Implementation sessions that have the file in context follow the status and comment conventions.
4. Breakdown signals trigger the template's self-diagnosis line; the human decides whether to build the neutral core from its spec in `fundamentals.md`.

## Error Handling

Inherits the access ladder. Linear unreachable mid-task: say so, fall back to mattpocock's local `.scratch/` ticket files, leave a `SYNC-TODO:` marker. Config file missing: skills behave exactly as they do today, with no Linear involvement. Missing labels or workflow states discovered at publish time: create labels on demand; a missing Needs Human state gets reported to the human with an offer to re-run setup.

## Testing

Manual acceptance pass, documented in the README:

1. In a scratch repo with mattpocock-skills installed, run `/setup-linear-tracking`; verify `docs/agents/issue-tracker.md` exists with real identifiers and the labels/state exist in Linear.
2. Run `/to-tickets` on a small plan; verify in Linear that issues exist in dependency order with native `blocks` edges, correct labels, and parent linkage.
3. Simulate a stop-and-ask moment; verify the issue lands in Needs Human with a comment stating the exact question.

No automated harness: this plugin is prompt material, and the superpowers eval harness does not apply outside that repo.

## Out of Scope (YAGNI)

- Implementing the neutral-core skill (specified only).
- Migration of existing tickets into Linear.
- Cross-repo and product-project machinery.
- Cycles, estimates, and stage labels.
- Any change to the superpowers repo or to mattpocock-skills upstream.
