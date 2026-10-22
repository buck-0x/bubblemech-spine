# Completion scopes and release stages

Date: 2026-10-22
Status: Implemented locally; live acceptance pending

## Problem

A Powertrain implementation reached Done when its reviewed PRs merged while hosted deployment, operational acceptance, and real-client verification were still outstanding. The source completion was correct; "Done" was read as "available to use". The plugin had one notion of completion (implementation verified, PR merged) and no way to say that an issue promised more than merged code.

## Goals and non-goals

Goals: let a repository say which issues complete at merge and which complete at accepted release; keep unfinished release work in non-completed Linear categories and visible from orientation; keep PR-driven completion for implementation work; give release work an explicit, evidence-backed closure route that needs no PR; make all of it opt-in and migratable without touching history or team automation.

Non-goals: a deployment tool, a Linear Releases integration, workspace-wide status names, per-repository hierarchy rules, or any automatic parent/child completion. Cycles, estimates, and cross-repo product tracking stay out of scope as before.

Anti-goals: silently renaming statuses, reclassifying historical Done issues, reopening completed work, changing team automation from a skill, or inferring deployment from a merge, acceptance from CI, or authority from a status.

## Platform facts verified (Linear docs, 2026-10-22)

From [Linear's GitHub integration docs](https://linear.app/docs/github):

- PR status automation is a **team setting** with five events (draft, opened, review requested, ready for merge, merged) and optional **target-branch** rules (exact or regex, with "no action" overrides). There is no per-issue, per-label, per-parent, or per-scope automation. Team automation therefore cannot tell an implementation issue from a feature issue; the only per-PR lever is the magic word.
- **Closing** words (`fixes`, `closes`, `resolves`, `implements`, ...) apply every mapped event, including the merge status. **Non-closing** words (`part of`, `contributes to`, `refs`, `towards`) still move the issue through the pre-merge statuses (open, review requested, ready for merge) and skip only the merge status. **Relation** words (`relates to`, `related to`) link the PR with no status change.
- With several linked PRs, the status changes when the final linked PR reaches the event.

From [parent and sub-issues](https://linear.app/docs/parent-and-sub-issues): parent auto-close and sub-issue auto-close are team settings, and status changes triggered by Git integrations respect them. A merged PR that completes the last implementation sub-issue therefore closes a feature parent when parent auto-close is on.

From [Releases](https://linear.app/docs/releases): a Business/Enterprise feature where CI reports deployments and release automations can move issues to a status on release completion; issues linked only through contributing PRs are not updated. The plugin does not depend on it; a repository that uses it may cite a release record as deployment evidence.

## Design

### 1. Completion scope

Every issue has one completion scope:

- **implementation** (default): complete when the verified change is merged, reviewed as required, and summarized. Source-only, documentation, tooling, and non-deployed work are implementation scope and need nothing new.
- **release**: complete when the promised change is deployed to its final target and accepted there. Declared by one team label, default name `scope:release`, overridable in the contract like the triage labels.

Scope is a label and nothing else: no custom field, no second status set, no description keyword. The label is applied when the issue is published: the publisher labels a parent whose spec or acceptance criteria promise deployment, hosting, or user or client acceptance, and a human may add or remove it at any time. An agent that finds such a promise on an unlabeled open issue proposes the label and asks before treating the implementation as the whole feature; it does not relabel on its own, and never relabels closed issues. With release tracking off (the default for existing contracts), the label is not provisioned and every issue is implementation scope, which is today's behavior.

### 2. Release stages

The contract maps a ladder of suggested stage names to this team's statuses. A repository maps any subset, in order, and names existing statuses where the meaning fits. Every mapped stage must be a non-completed category (`unstarted` or `started`); the ladder ends at the team's Done. When setup creates a missing status, Ready for Dev is created in `unstarted` (no release work has started) and the three acceptance stages in `started`; reuse of an existing status keeps its category when it is non-completed. Before its first mapped stage a release-scope issue sits in Todo or In Progress as the repository prefers; the plugin does not manage that status, and orientation reports it as `implementation in progress` without a branch-claim warning.

| Stage | Meaning | Entry evidence recorded on the issue |
|---|---|---|
| Ready for Dev | implementation complete, nothing deployed | every implementation issue it depends on is closed, with PR or commit references |
| Dev Acceptance | deployed to dev, acceptance pending | artifact (version, digest, or SHA), target (environment name or URL), when, by whom or which run, link |
| Ready for Production | dev accepted, production pending | who accepted, what was checked, when, link; production authorization by the named authority when the contract requires one |
| Production Acceptance | deployed to production, acceptance pending | artifact, target, when, by whom or which run, link |
| Done | production accepted | who accepted, what was checked, when, link |

Each release-scope issue declares its own **release target**: its `## Release evidence` block lists the mapped stages up to that target, and Done for that issue means that target's acceptance. A feature parent normally targets production acceptance; a per-environment release sub-issue such as "Deploy and accept on dev" lists Ready for Dev, Dev Acceptance, and Done, and is Done at dev acceptance. The block has one line per listed stage. The current stage is the highest stage whose entry evidence is recorded; the status is expected to match and a mismatch is reported, never silently corrected. Needs Human remains an interruption: a release-scope issue waiting for a specific answer (for example production authorization) moves to Needs Human with the exact question and returns to its evidenced stage when answered. Needs Human is never a stage.

### 3. PR linkage and closure routes

| Issue | Magic word | Status route |
|---|---|---|
| Implementation issue the PR completes | `Fixes <ID>` | PR events, as today; Done on merge |
| Implementation-scope container (a parent whose own scope is implementation) | `Part of <parent-ID>` | PR events except merge, as today |
| Release-scope issue (feature parent, or a release issue) | `Related to <ID>`, or hierarchy alone | never PR events; manual with evidence |

`Part of` is withheld from release-scope issues because non-closing words still apply the open and review statuses, which would pull a feature sitting at Dev Acceptance back to In Progress on a hotfix PR. The relation word keeps the PR visible on the feature without a status effect.

Release-scope transitions are manual at every stage, with and without the GitHub integration: the agent or human sets the mapped status only after recording the stage's entry evidence; Done is set only with production acceptance evidence. Required review, acceptance, and authorization gates are unchanged; a stage that needs a human decision uses Needs Human.

Team settings required when release tracking is on, all reported for a human to change and never changed by a skill: parent auto-close off, sub-issue auto-close off, inactivity auto-close off, and no PR or commit automation event targeting a mapped stage status (a merge rule that lands in `Dev Acceptance` would infer deployment from a merge). The default merge-to-Done rule stays; it serves implementation issues.

### 4. Feature pattern

Minimal shape, not a mandate:

- A **feature parent** carries the release scope, the spec permalink, the `## Release evidence` block, and an assignee who owns the next release action.
- **Implementation sub-issues** carry no scope label and complete by PR.
- Optional **release sub-issues** (for example "Deploy and accept on dev") carry the release scope when a repository wants per-environment tracking; implementation issues `blocks` them.

A release-scope issue cannot enter Ready for Dev while an implementation issue it depends on (a sub-issue, or a `blocks` source) is open. Standalone release-scope issues blocked by standalone implementation issues are equally valid; hierarchy is optional. Nothing completes a release-scope parent from its children or children from a parent; the plugin keeps auto-close off and completes release-scope issues only through the release route. Any parent-closure convention a contract carries for implementation-scope parents (such as the last sub-issue's PR listing `Fixes <parent-ID>`, proposed on an unmerged sibling branch) is scoped to implementation parents by this design and must except release-scope parents when it lands.

### 5. Reporting

Orientation and completion summaries for release-scope issues state: current stage (one of implementation complete, deployed to dev, dev accepted, deployed to production, production accepted, or earlier), open blockers, owner, and next action (the next stage's entry evidence). Orientation (which needs a spine) adds a Release obligations table and warnings for stage/status mismatch, missing owner, early closure without evidence, and a configured release label that is missing from the team; repositories without a spine see obligations in completion summaries and retirement prefaces. Nothing is inferred: a merge is not a deployment, a green run is not acceptance, and a status is not authority.

### 6. Document lifecycle

Retirement still triggers when a plan's parent is Done and its children are closed. The parent's scope decides what Done meant:

- Implementation-scope parent: retire as today. When a linked release-scope issue is still open (via `blocks`, relation, or parent), the Document preface adds `Release obligations outstanding at retirement: <ID> (<stage>, owner <name>)`, the completion report names it, and the ledger row is unchanged.
- Release-scope parent: Done means production accepted, so retirement is complete. If the evidence block is incomplete for a Done parent, the preface records `Release evidence incomplete at retirement: <stages>` instead of blocking; Linear is trusted, the gap is recorded.

Frozen spec bodies, Deviations, spine amendments, and ledger permalinks are untouched; release evidence is never written into the spec.

### 7. Setup, migration, validation

Setup asks once whether to track releases. On yes it lists existing team statuses, proposes a mapping per stage (reuse near-misses such as `In QA` or `Deployed` with confirmation, create missing statuses only with approval in the categories section 2 gives), provisions the scope label, reads PR automations and auto-close read-only, and writes the contract's `## Completion scope and release stages` section. On no the section records `Release tracking: off` and nothing is provisioned.

Migration proposes the same section, together with the template's scope-aware sentences, as its own manifest item for existing contracts, defaulting to off, with the label and each stage status as separate approvals; re-running with the section present and on proposes nothing, and present and off asks once. When release tracking is turned on, migration lists the project's open parent issues (repo-reachable, with sub-issues) as per-issue opt-ins for the scope label, defaulting to none; the human names which promise a release. Existing contracts keep implementation-only behavior until the section is written. Migration never renames statuses, reclassifies Done issues, reopens anything, labels closed issues, or changes automation; the report lists the exact team-setting changes a human must make.

Validation adds rows: release label present and active; every mapped stage resolves to an active state in a non-completed category; the three auto-close rows become FAIL rather than WARN when release tracking is on, and a contract that both turns release tracking on and explicitly permits one of them is a policy conflict reported UNVERIFIED with the contract named as the next step; no Git automation event targets a mapped stage; Linear release automations, which the inspected schema does not expose, are a manual check.

## What is left to the builder

Exact section wording, the evidence line format, which orientation column carries the stage, the migration edit's anchor, and the scenario fixtures. The Powertrain example uses illustrative identifiers and a status list shaped like the real team's; its mapping choices are proposals for the user to confirm.

## Acceptance

`tests/completion-scope-scenarios.md` covers: source-only completion by PR; feature with merged implementation and pending deployment; dev accepted with production pending; release acceptance without a closing PR; non-deployed documentation or tooling work; Needs Human during release; existing custom statuses and partially configured repositories; automation that would close the feature early; retirement with separate release obligations; repeated setup and migration. Static checks run locally; live Linear and both agent environments remain separate acceptance.
