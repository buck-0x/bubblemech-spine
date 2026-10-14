# Project Spine: Defining, Structuring, and Updating It

**Date:** 2026-09-20
**Status:** Implemented; superseded in part by `docs/specs/2026-09-20-require-project-design.md` (decision 5: the Linear side is skipped only when Linear is unreachable, never for a `none` project); superseded in part by `docs/specs/2026-10-01-serialize-spine-amendments-design.md` (decision 6 and `amend-spine` step 5: an amendment is a spine-only pull request against a freshly fetched default branch that must pass the `validate-spine` check and merge before the triggering flow continues, not a commit pushed directly); superseded in part by PR #4, Codex plugin support, which has no spec (decision 7, the "CLAUDE.md block" artifact, `amend-spine` step 4, and `W-2`: the always-loaded excerpt lives in `AGENTS.md`, rendered from `templates/spine-block.agents.md`, and the spine skills no longer write `CLAUDE.md`)

## Problem

This plugin defines per-feature spines well: a parent issue with sub-issues and `blocks` edges, an in-flight spec and plan linked by permalink, a Deviations section, a retired Document, and a ledger row. It defines no project-level spine. A fresh session learns what the project is, its constraints, its architecture, and its vocabulary only by reading the code and whatever specs happen to be in flight; it learns what is being worked on now, and by whom, only by opening Linear and inferring. Nothing states project intent, nothing says which statements are settled, and nothing tells a session that another session already holds a piece of work.

The research behind this design (BMAD, GitHub spec-kit, Kiro, OpenSpec, Cline memory bank, Shape Up, ADR/MADR, Amazon PR/FAQ, Linear's own project model) converges on four layers: a tiny always-loaded rules block, an intent document, an architecture-and-decisions layer with stable IDs, and a work-state ledger kept separately. The systems differ on whether the intent layer is frozen or living, and on where "now" lives. Two failure modes recur: a hand-written "current state" file goes stale fastest (Cline's `activeContext.md`), and course-correction that rewrites history destroys the record (BMAD issue #1930). OpenSpec's archive step, which folds a finished change back into living truth, is the one mechanism that keeps the spine honest as work completes.

Two constraints from this plugin's existing designs hold: Linear is the source of truth for work state, and specs are frozen at approval and archived with a Deviations section at retirement.

## Decisions

1. **The spine's job is agent orientation.** Human alignment and consistency gating are secondary effects, not design targets.
2. **Split by volatility.** Stable framing lives in repo files. The volatile layer (open efforts, open maps, active claims, recent changes) is derived from Linear and git at orientation time and is never written to the repo.
3. **Stable content is five sections in one file**, `docs/agents/spine.md`: purpose and success, constraints and non-goals, architecture, vocabulary, working agreements. Working agreements are pointers only; rules live in the tracker contract and CLAUDE.md.
4. **Every statement carries a stable ID** (`P-n`, `C-n`, `A-n`, `V-n`, `W-n`). IDs are never renumbered or reused. A withdrawn statement stays in place marked `(superseded by <ID> on <date>)` or `(withdrawn <date>)`.
5. **Rationale lives in an append-only log**, `docs/agents/spine-log.md`, one entry per amendment. The spine states; the log explains.
6. **Amendments happen only at events**: spec approval, plan retirement, human request. Each amendment is one commit produced by one skill, `amend-spine`. Between events the spine is read-only; a session that finds it wrong adds a `SPINE-TODO:` line to its completion comment and final report.
7. **A small always-loaded block** in CLAUDE.md, generated from `spine.md` and stamped with the spine version it came from (a commit SHA is impossible, since the block and the spine land in the same commit), carries the `P` and `C` statements and a pointer to the orientation skill. Under 40 lines.
8. **Orientation is an explicit skill**, `orient-spine`, run by the human or by a session before it picks up or plans work. It reads the stable layer, derives the volatile layer, and prints a briefing. No auto-trigger.
9. **Concurrency signal is In Progress plus a matching pushed branch.** A branch matches when its name contains the Linear identifier, case-insensitive, as a whole segment: Linear's own `branchName` format (`btw/eng-142-retry-policy`) and a bare `ENG-142-retry-policy` both match. Needs Human counts as In Progress for claim purposes: the claim holds while the session waits. When the repo has no remote, In Progress alone is the signal and the briefing says so on every run.
10. **Home is this plugin.** Templates, skills, and tracker-contract sections live here. The `spine.md` and log formats contain nothing Linear-specific beyond a project URL line and the Linear column of the vocabulary table, so they can move upstream later.
11. **One file until it is too big.** When `spine.md` passes 300 lines, `amend-spine` offers a split to `docs/agents/spine/<section>.md` with IDs intact, as a separate patch-level amendment.

## Artifacts

### `docs/agents/spine.md`

Header block, then five sections.

```markdown
# Spine: <project name>

Version: 1.2.0 | Ratified: 2026-09-20 | Last amended: 2026-10-03
Amendments: docs/agents/spine-log.md | Linear project: https://linear.app/...

Statements below are settled. Rationale lives in the log. Do not edit this
file directly; run amend-spine. Current work state lives in Linear; run
orient-spine to see it.

## Purpose and success

- **P-1.** <what the project is and who it serves>
- **P-2.** <what project-level done looks like>

## Constraints and non-goals

- **C-1.** <hard boundary or principle that overrides local convenience>
- **C-2.** <out-of-scope item> (superseded by C-4 on 2026-10-03)

## Architecture

- **A-1.** <component>: <one-line role>. Lives at `<path>`.

## Vocabulary

| ID | Term | Means here | In Linear | In code |
|---|---|---|---|---|
| V-1 | ... | ... | ... | ... |

## Working agreements

- **W-1.** Tracking conventions: `docs/agents/issue-tracker.md`.
- **W-2.** Session rules: `CLAUDE.md`.
```

Each statement is one to three sentences. Sections with nothing ratified hold the single line `None ratified yet.`

### `docs/agents/spine-log.md`

Append-only. Entry format:

```markdown
## 2026-10-03 · 1.2.0 · plan retired: ENG-140

- Superseded C-2 by C-4: CSV export moved from out-of-scope to deferred.
- Added A-6: export worker, lives at `src/export/`.
- Accepted drift, no spine change: retry policy (Deviations entry 1 of the widget spec).
- Why: the customer reinstated the export requirement mid-plan; see ENG-150's cancellation comment and PR #91.
```

The first entry has trigger `ratified` and version 1.0.0. A retirement that changes nothing still writes an entry with the single line `No spine changes; reviewed <n> Deviations entries.`

### CLAUDE.md block

```markdown
<!-- spine:begin generated from docs/agents/spine.md version <x.y.z> -->
## Project spine (excerpt)

Purpose: <P statements, one line each>
Constraints: <C statements, one line each>

Before picking up or planning work, run orient-spine. Full spine:
docs/agents/spine.md. Do not edit it directly; run amend-spine.
<!-- spine:end -->
```

Nothing outside the markers is touched. When CLAUDE.md is absent, setup creates it holding only the block.

### `templates/spine-section.linear.md`

Instantiated at a `SPINE-SECTION` marker in `docs/agents/issue-tracker.md`, the same mechanism the wayfinding section uses. Contents:

- Pointer to `spine.md` and the read-only rule, with the `SPINE-TODO:` convention.
- The three amendment triggers and the retirement spine step (below).
- Branch naming: use the issue's Linear `branchName` verbatim, or any name that contains the identifier as a whole segment (`ENG-142-retry-policy`, `btw/eng-142-retry-policy`).
- Claim staleness window, default 72 hours, editable here.

## Skills

### `setup-spine`

Run once per repo, on request. Refuses to run when `spine.md` exists; points at `amend-spine` instead.

1. **Introspect.** Read README, CLAUDE.md, the tracker contract, `docs/agents/design-history.md` rows, in-flight specs and plans, and the Linear project description when reachable. Draft candidate statements per section, each tagged with its source.
2. **Interview.** Walk the human through the draft one section at a time; confirm, edit, strike. Unsourced statements are never invented; an empty section gets `None ratified yet.`
3. **Write** `spine.md` at 1.0.0, `spine-log.md` with the `ratified` entry, and the CLAUDE.md block.
4. **Wire the tracker contract.** Instantiate `templates/spine-section.linear.md` at the `SPINE-SECTION` marker. If the contract lacks the marker (pre-dates this design), append the section before "If this file is not enough."
5. **Link both ways.** Record the Linear project URL in the spine header; offer to append one line to the Linear project description pointing at the spine's repo permalink. Skip the Linear side when project is `none`.
6. **Commit** `spine.md`, `spine-log.md`, CLAUDE.md, and `issue-tracker.md` together: `chore: ratify project spine`.

### `orient-spine`

Writes nothing to the repo. Invoked as `/orient-spine`.

1. **Stable read.** Read `spine.md`. Compare the CLAUDE.md block's version stamp to the `Version` in the spine header; if they differ, report `spine block stale` and offer regeneration. Check that the last commit touching `spine.md` also touches `spine-log.md`; if not, report `spine edited without log entry at <sha>` and do not revert.
2. **Work map from Linear.** Via the tracker contract's team and project and the access ladder: open parent issues (issues with sub-issues) with state and open-sub-issue count; open `wayfinder:map` issues with frontier size; the latest project update if any.
3. **Claim check.** For each issue in In Progress, look for a remote branch whose name contains the identifier as a whole segment (case-insensitive; segment boundaries are `/`, `-`, start, and end) and read its last commit date. Classify:
   - `active`: branch pushed within the staleness window.
   - `possibly stale`: branch exists, older than the window.
   - `claimed, no branch`: In Progress with no matching branch.
   - No remote configured: every In Progress issue is `active (state-only fallback)` and the briefing carries a standing note that the fallback is in effect.
   Also list `branch without claim`: remote branches matching an open issue that is not In Progress.
4. **Recent history.** Last five log entries; last five `design-history.md` rows.
5. **Briefing.** Fixed shape: purpose in one line; constraints; table of open efforts (ID, title, state, open sub-issues, claim status); open maps with frontier size; recent amendments and retirements; warnings (stale block, unlogged edit, stale claims, branches without claims, Linear unavailable, fallback in effect).

Linear unreachable: print the stable half, mark the volatile half `unavailable`, never guess.

### `amend-spine`

Takes a trigger (`spec approved: <path>`, `plan retired: <ID>`, `human request`, `regenerate block`, `split`) and the proposed changes. Produces exactly one commit.

1. Apply statement changes: new IDs at the end of their section; superseded or withdrawn markers in place; pointer edits.
2. Bump the version: **major** when a `P` or `C` statement is superseded or withdrawn; **minor** when statements are added or an `A`, `V`, or `W` statement is superseded or withdrawn; **patch** for wording, pointer fixes, block regeneration, the split, and an empty change set (a no-change retirement).
3. Append the log entry: date, version, trigger, IDs touched, dispositions, why.
4. Regenerate the CLAUDE.md block and stamp.
5. Commit `spine.md`, `spine-log.md`, and CLAUDE.md (plus the new section files on a split): `chore: amend spine (<trigger>)`. Nothing else in the commit. Push it, matching the retirement flow's push-at-each-stage habit.
6. If `spine.md` now exceeds 300 lines and the trigger was not `split`, offer the split as a follow-up amendment.

## Amendment triggers

**Spec approval.** Before a spec is frozen, the approving session reads `spine.md` and walks the spec's decisions against it. A decision that contradicts a `C` or `A` statement stops for the human: amend the spine, or change the spec. A decision introducing a project-level fact (new component, new term, new boundary, changed success criterion) is promoted to a new statement via `amend-spine` with trigger `spec approved`. The spec itself is not annotated; at retirement the spine step infers which statements a Deviations entry touches from the entry's text and the current `spine.md`. The step is documented in the tracker contract's spine section; superpowers' brainstorming skill is untouched.

**Plan retirement.** A new step in the retirement flow, between the Deviations reconciliation commit and Document creation:

1. Read the reconciled Deviations section. For each Changed, Dropped, or Added entry, record one disposition: amends statement `<ID>`, adds a statement, or accepted drift with no project-level effect.
2. Re-verify every `A` pointer whose path appears in the plan's PR or commit file lists; fix moved ones.
3. Collect any `SPINE-TODO:` lines from the sub-issues' completion comments and dispose of each the same way.
4. Run `amend-spine` with trigger `plan retired: <ID>`. When nothing changes, the log still gets the `No spine changes` entry.

Ordering in the revised retirement flow: reconcile Deviations (commit when changed, push), then amend spine (commit, push), then create Document, then ledger row, then delete spec and plan (commit, push). The spine commit does not touch the spec file, so the ledger permalink still pins the spec's last version from the reconciliation step.

**Human request.** Run `amend-spine` with trigger `human request`.

## Changes to existing pieces

- `templates/issue-tracker.linear.md`: `SPINE-SECTION` marker before "If this file is not enough"; branch naming convention under working conventions; retirement flow gains the spine step.
- `templates/spine-section.linear.md`: new.
- `templates/spine.md` and `templates/spine-log.md`: new, the shapes above with placeholders.
- `skills/setup-spine/`, `skills/orient-spine/`, `skills/amend-spine/`: new.
- `skills/setup-linear-tracking/SKILL.md`: step 7 offers `setup-spine`, the way step 5 offers wayfinder; declining leaves the marker.
- `skills/migrate-linear-tracking/SKILL.md` and `references/migrate-retrofit.md`: retrofit lane handles the `SPINE-SECTION` marker for existing contracts. For completed plans retired retroactively in the `Not reconciled` tier, the spine step runs only when the human opts in on the manifest line, since there is no evidence to reconcile against; the log entry then reads `Not reconciled: migrated plan, no evidence.`
- `references/graphql.md`: new `## Spine` section with the recipes `orient-spine` and `setup-spine` need (open parent issues, issues by state name, project URL and latest update, project description update); `setup-spine` refreshes a repo's `docs/agents/linear-graphql.md` copy when it lacks the section.
- `references/fundamentals.md`: ninth invariant, **Project spine**: stable framing in the repo with stable IDs, current state derived from the tracker and never written, amendments only at defined events with an append-only log.
- `README.md`: What's inside table, How it works paragraph, acceptance tests 12 to 16.
- `docs/specs/2026-09-14-spec-deviations-design.md`: annotated superseded-in-part (retirement flow gains the spine step between reconciliation and Document creation).

## Error handling

- Linear unreachable during `orient-spine`: stable half printed, volatile half `unavailable`. During `amend-spine`: the commit proceeds; the Linear project-description pointer update, when needed, becomes a `SYNC-TODO:`.
- Block stamp mismatch: reported by `orient-spine`; regeneration is a patch amendment with a log entry.
- `spine.md` edited outside `amend-spine`: detected by the missing log entry, reported, never reverted. The human decides.
- No remote: state-only fallback, announced on every briefing.
- Branch without claim: reported; usually a session forgot to move the issue.
- Size threshold crossed: split offered after the triggering amendment lands, never inside it.
- `setup-spine` on a repo with an existing `spine.md`: stop, point at `amend-spine`, write nothing.
- Spec approval finds a contradiction and the human is unavailable: the spec is not frozen; the session records the conflict in the spec's header as `Spine conflict: C-2 (unresolved)` and stops. `orient-spine` lists unresolved conflicts found in in-flight spec headers as warnings.

## Testing

Manual acceptance, added to the README as tests 12 to 16:

12. **Setup.** In a scratch repo with the tracker contract present, run `setup-spine`. Verify `spine.md` at 1.0.0 with every statement traceable to a source or the interview, the `ratified` log entry, a CLAUDE.md block stamped `1.0.0`, and the tracker contract carrying the spine section with no marker left.
13. **Orientation.** Create one In Progress issue with a branch pushed today, one with a branch pushed four days ago, one with no branch, one open map with two frontier tickets. Run `orient-spine`. Verify classifications `active`, `possibly stale`, `claimed, no branch`, and the map's frontier count of two.
14. **Spec approval.** Approve one spec contradicting a `C` statement and one adding a component. Verify the first stops with the conflict recorded in its header, and the second produces a minor amendment commit and a log entry, with the spec file unchanged.
15. **Retirement.** Retire a plan whose Deviations hold one entry touching an `A` statement and one accepted drift. Verify the amendment commit sits between the reconciliation commit and Document creation, and the log records both dispositions.
16. **Guardrails.** Hand-edit `spine.md` without a log entry and run `orient-spine`; verify the `edited without log entry` warning. Run `amend-spine` with `regenerate block`; verify a patch bump and a log entry.

## Out of scope (YAGNI)

- Auto-triggering orientation on session start.
- A written "current state" or "active context" file; the volatile layer is always derived.
- Cross-repo or initiative-level spines.
- Consistency gating as a blocking CI check; the spec-approval walk is a session step, not automation.
- Per-statement Linear issues or labels.
- Changes to superpowers' or mattpocock-skills' own skills.

## Deviations

Departures from the design above, recorded as they happened. Each entry
names what the spec said, what was built instead, and why.

- **Skills, setup-spine step 5 (link both ways).** Spec: the Linear project description points at the spine's repo permalink. Built: a link to `docs/agents/spine.md` on the default branch. Why: a commit-pinned permalink freezes at version 1.0.0 and nothing refreshes it after amendments; the pointer's job is to find the current spine. PR #2.
- **Added: Publishing tickets pointer.** No spec basis; "Changes to existing pieces" lists only the marker, the branch convention, and the retirement step for the adapter. Built: a "Spine walk before publishing" bullet in the adapter's Publishing tickets section that routes the approving session to the Spine section's spec-approval walk. Why: to-tickets is the flow that runs at approval; without the pointer the walk was reachable only through a nested bullet elsewhere in the file. PR #2.
