# Spec Deviations: Keeping the Archived Spec Honest

**Date:** 2026-09-14
**Status:** Approved

## Problem

The retirement lifecycle (`docs/specs/2026-08-28-spec-plan-retirement-design.md`) archives a spec's full body as a Linear Document when its plan's parent issue reaches Done. The spec is written and frozen at brainstorm time, before planning and implementation. By retirement, the build has usually departed from it: a decision was made differently, a section was never built, a capability shipped with no spec basis. The archived Document then presents pre-build intent as if it were the design that shipped, and the ledger header's promise of "historical design rationale" is quietly wrong.

Two constraints from the retirement design still hold and shape the fix:

1. An in-flight spec's single source of truth is the repo file; nothing about it is copied to Linear until retirement.
2. The spec must not be rewritten to match the build. Specs are uniquely good at recording why decisions were made; PRs already record what shipped. Rewriting loses the rationale.

## Decisions

1. **The archived Document represents original intent plus deltas.** The approved design sections stay frozen verbatim. A `## Deviations` section appended to the spec records where and why the build departed. Both intent and reality survive.
2. **Deviations are captured continuously, then reconciled at retirement.** Sessions record a deviation at the moment they knowingly depart from the spec while working a sub-issue. At retirement, the retiring session also performs a reconciliation pass over the sub-issues' PRs to catch anything unrecorded. Continuous capture is the primary source; the pass is the safety net.
3. **The record lives in the spec file.** The `## Deviations` section is the spec's last section and the only part of an in-flight spec a session may edit. It is created on first need, never at brainstorm time; an empty section invites filler. The working sub-issue's completion comment gets one pointer line ("Deviation recorded in spec: <short name>") so the Linear side is not blind, but the file is the record.
4. **Threshold: decision-level, plus dropped and added scope.** Three entry kinds:
   - **Changed:** the build contradicts something the spec states as a decision, requirement, interface, or scope boundary.
   - **Dropped:** a spec item that shipped nowhere.
   - **Added:** a shipped capability with no spec basis.
   Implementation details the spec never pinned down (file names, internal helpers, test structure) are not deviations. Dropped and added are called out because nothing in the code points at them; they are the deviations most often missed.
5. **Every entry cites its evidence:** the issue identifier and, when one exists, the PR. Entries written during the reconciliation pass carry a trailing `(reconstructed at retirement)` so a later reader knows the rationale is inferred from PRs rather than captured live.
6. **Silence is not a claim.** If retirement finds no deviations, the section is still written, with the single line `None recorded; reconciled against all sub-issue PRs at retirement.` An absent section is exactly the ambiguity this design removes.
7. **The Document opens with a preface** stating the approval date, that the Deviations section records departures, and that the parent issue and its PRs are authoritative for what shipped. When the reconciliation pass judges the design sections misleading even with deltas, the preface gains one line: `Substantially diverged; read the Deviations section first.` Frozen sections are never rewritten.
8. **Oversized specs keep the Deviations section verbatim.** When the Document holds a summary plus permalink instead of the full body, it still carries the full `## Deviations` section unsummarized. It is the part most likely to be consulted.
9. **Migration reconciles in tiers.** Completed plans found at inventory predate this rule. The opt-in retirement line item reconciles with the best evidence available and names the tier in the manifest:
   - Sub-issues with linked PRs exist: full reconciliation pass as at go-forward retirement.
   - Otherwise: reconcile against git history touching the plan's task areas between the spec date and the last checkbox tick; record findings as reconstructed.
   - Evidence too thin to judge: write `Not reconciled: migrated from file-based tracking without PR linkage; treat the design above as pre-build intent.` Never write `None recorded` from silence.
10. **The rule lives in the issue-tracker adapter**, alongside the retirement rule it extends. Superpowers' own skills are untouched; brainstorming never sees the section because it is created after approval.

## Deviations section format

```markdown
## Deviations

Departures from the design above, recorded as they happened. Each entry
names what the spec said, what was built instead, and why.

- **Spec section 3, retry policy.** Spec: exponential backoff with jitter. Built: fixed 2s retry, three attempts. Why: the upstream API rate-limits per minute, so jitter bought nothing. Issue: ENG-142, PR #88.
- **Dropped: spec section 5, CSV export.** Not built. Why: deferred to a follow-up after the customer withdrew the requirement. Issue: ENG-150 (closed as Canceled).
- **Added: bulk-delete endpoint.** No spec basis. Why: needed for the migration script in ENG-147. PR #91.
- **Spec section 6, cache TTL.** Spec: 24h. Built: 1h. Why: inferred from PR #93's description citing stale-read reports. Issue: ENG-151. (reconstructed at retirement)
```

## Retirement flow, revised

The reconciliation pass is a new step; nothing existing is removed.

1. Re-read the parent issue; if any sub-issue is open, do not retire. (Unchanged.)
2. **Reconciliation pass.** For each sub-issue, read the completion comment and the linked PR description. Walk the spec's decisions, requirements, interfaces, and scope items against that evidence for changed, dropped, and added items. Append unrecorded deviations as reconstructed entries. A sub-issue with neither PR link nor completion comment gets its own entry: `Unverifiable: <id> has no PR link or completion comment.` If the section does not exist and nothing diverged, write the `None recorded` line. Compare the file above the Deviations line against the spec's approval commit (the commit that added the file: `git log --diff-filter=A --format=%H -- <spec path>`); any diff there is reported as `SYNC-TODO: spec body edited mid-flight at <sha>` and not reverted.
3. Create the Linear Document from the file's full body, Deviations included, opening with the preface. Oversized rule per decision 8. (Extended.)
4. Ledger row. (Unchanged; the commit-pinned permalink now resolves to the reconciled version because the retiring commit contains the last edit.)
5. Delete spec and plan files; one commit. (Unchanged.)

Ordering guarantees are preserved: the reconciliation edit and the Document creation both precede deletion, so a crash loses nothing.

## Architecture

Changed files in the plugin:

- `templates/issue-tracker.linear.md`: new "Recording deviations" subsection under the work-time conventions (format, three kinds, threshold, completion-comment pointer, frozen-sections rule); "Retiring specs and plans" gains the reconciliation step, the preface, and the oversized adjustment.
- `references/fundamentals.md`: entity mapping rows note the Deviations section as the one permitted mid-flight edit and as carried by the retired Document.
- `references/migrate-superpowers.md`: reconciliation tiers for retroactive retirement.
- `skills/migrate-linear-tracking/SKILL.md`: the manifest's retirement line item names the reconciliation tier.
- `README.md`: acceptance tests 8 and 9 extended; tests 10 and 11 added.
- `docs/specs/2026-08-28-spec-plan-retirement-design.md`: annotated superseded-in-part (decision 3's "full body" now includes the Deviations section and preface; the ledger header claim is now made true by this design rather than assumed).

## Error handling

- Deviation recorded but Linear unreachable for the completion-comment pointer: the file entry is the record; add a `SYNC-TODO:` line to the report.
- Reconciliation finds an unverifiable sub-issue: record the gap as an entry, never skip silently.
- Reconciliation finds substantial divergence: archive as intent plus deltas regardless; add the preface line. Never rewrite frozen sections.
- Frozen section edited mid-flight: flag with `SYNC-TODO`, do not revert; the human decides.
- Crash mid-retirement: unchanged guarantees; reconciliation and Document creation precede deletion.

## Testing

Extends the README acceptance scenarios:

- **Test 8 (retirement, go-forward) gains:** during work on one sub-issue, knowingly deviate from the spec. Verify the spec file gains a Deviations entry citing issue and PR, the completion comment carries the pointer line, and the frozen sections are byte-identical to the approval commit. At retirement, verify the Document opens with the preface, ends with the Deviations section, and the ledger permalink resolves to the reconciled version.
- **Test 9 (retirement, migration) gains:** the manifest line item names the reconciliation tier; a completed plan with no PR linkage produces the `Not reconciled` section, not `None recorded`.
- **Test 10, new:** retire a plan with no deviations. Verify the Document carries the explicit `None recorded; reconciled...` section.
- **Test 11, new:** retire a plan whose spec is oversized. Verify the Document holds the summary, the full Deviations section verbatim, and the permalink.

## Out of scope (YAGNI)

- Retroactively adding Deviations sections to Documents already retired before this rule.
- Any change to how brainstorming or writing-plans produce specs or plans.
- Per-deviation Linear issues, labels, or custom fields.
- Two-way sync of deviations between the file and Linear.
