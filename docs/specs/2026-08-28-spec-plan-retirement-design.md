# Spec/Plan Retirement Lifecycle

**Date:** 2026-08-28
**Status:** Approved; superseded in part by `docs/specs/2026-09-14-spec-deviations-design.md` (decision 3: the archived body opens with a preface and includes the reconciled `## Deviations` section, and the ledger permalink pins the reconciliation commit; decision 6: "never a partial body" becomes "never a partial copy of the frozen sections"; error handling: the reconciliation commit precedes Document creation)

## Problem

Spec and plan documents accumulate in tracked repos. Every brainstorm/plan cycle adds files under `docs/specs/` and `docs/plans/` (or `docs/superpowers/…`), and nothing ever removes them. The harm is agent context pollution: sessions exploring the repo read stale specs describing superseded designs, and stale plans whose unchecked boxes pattern-match as open work even though the work finished or moved to Linear. This plugin makes Linear the source of truth for work state; leftover planning files actively contradict that.

Two prior findings feed this design:

1. `obra/superpowers` has no `linear-workflow` skill and reads no `.superpowers/linear.yml`; the go-forward story for superpowers-only repos in the migration design (decision 6) is fictional and must be replaced.
2. Creating Linear Documents from in-flight specs duplicates a living document; the copies drift.

## Decisions

1. **Specs and plans live in the repo only while work is in flight.** Superpowers' own skills write them there and execution reads them there; that stays untouched.
2. **Retirement triggers when a plan's work completes**: all of the plan's tasks are done (the Linear parent issue reaches Done). Not per-PR; plans can span multiple PRs.
3. **On retirement:**
   - Delete the plan file. Its content already exists as the parent issue and sub-issues, and git history keeps the file.
   - Archive the spec's full body as a Linear Document titled `Spec: <feature>` in the repo's project, linked from the parent issue; then delete the spec file.
   - Append one line to the ledger (see below).
   - Commit deletions and ledger line together as a single retirement commit.
4. **Ledger, not stubs.** A single file, `docs/agents/design-history.md`: a short header explaining what it is, then one line per retired spec with title, Linear Document URL, completion date, and a commit-pinned GitHub permalink to the file's last version. SHA permalinks survive deletion, so the git-native fallback never breaks. Per-spec stub files are forbidden; they re-accumulate and defeat the purpose.
5. **No spec Document while in flight.** An active spec's single source of truth is the repo file; the parent issue links to it by repo permalink. The Linear Document is created only at retirement, when the spec is frozen, so two editable copies never coexist. This supersedes the migration lane rule that created `Spec: <feature>` Documents for active specs.
6. **Oversized or asset-laden specs** (over 20,000 characters, or referencing repo-relative assets): at retirement the Document holds a short summary plus the commit-pinned permalink instead of the full body. Never a partial body.
7. **The rule lives in the issue-tracker adapter** (`templates/issue-tracker.linear.md`). This plugin does not own superpowers' skills, so retirement is documented where tracked-repo sessions actually look. Sessions perform retirement when they observe a plan's parent issue reaching Done.
8. **Superpowers-only repos get the adapter file** as their go-forward config, replacing the `.superpowers/linear.yml` emission (which no superpowers skill reads). Migration design decision 6 and acceptance test 3 are rewritten accordingly.
9. **Migration applies retirement retroactively.** Completed plans/specs found at inventory are proposed for retirement in the manifest as opt-in line items. In-flight artifacts stay in the repo; their issues link by permalink. The source-disposition rule softens from "annotated, never deleted" to "never deleted without manifest approval."

## Architecture

Changed files in the plugin:

- `templates/issue-tracker.linear.md`: new Retirement section (trigger, steps, ledger format, oversized rule).
- `references/migrate-superpowers.md`: drop the `linear.yml` schema; spec mapping becomes permalink-link for in-flight, retirement for completed; go-forward config becomes the adapter file.
- `references/fundamentals.md`: note the ledger file if it enumerates repo artifacts.
- `docs/specs/2026-08-27-migrate-linear-tracking-design.md`: decision 6, the mapping table, source disposition, and acceptance test 3 updated to match (annotated as superseded-in-part rather than rewritten, per repo convention).
- `skills/migrate-linear-tracking/SKILL.md`: manifest gains opt-in retirement line items; import step reflects the new spec mapping.

## Ledger format

```markdown
# Design History

Retired specs live in Linear Documents; this ledger is the index.
Fetch the Document when you need historical design rationale. Do not
treat entries here as open work.

| Spec | Linear Document | Completed | Last version |
|---|---|---|---|
| Widget pipeline | https://linear.app/... | 2026-08-28 | https://github.com/org/repo/blob/<sha>/docs/specs/... |
```

## Error handling

- Retirement is ordered create-Document-first, delete-files-second: a crash leaves a duplicate Document (harmless; caught by title dedup on the next attempt), never a lost spec.
- Linear unreachable at retirement: skip, leave the files in place, note a `SYNC-TODO:` marker per fundamentals; retry on a later session.
- Parent issue Done but tasks incomplete (state drift): trust Linear per fundamentals, but re-read immediately before acting; if sub-issues are open, do not retire.

## Testing

Extend the existing acceptance scenarios with a retirement run:

1. Complete a plan's parent issue, run a session against the adapter: verify Document content matches the spec file, ledger line is well-formed, both files are deleted in one commit, and a re-run proposes nothing.
2. Migration against a repo with one completed and one in-flight plan: completed pair is proposed as opt-in retirement; in-flight pair is imported with permalink links and files left in place.
3. Superpowers-only repo: verify the adapter file is written and no `.superpowers/linear.yml` is emitted.

## Out of scope (YAGNI)

- Retiring documents in repos that never adopt Linear tracking.
- Migrating existing GitHub wikis or other archives into Linear Documents.
- Any change to superpowers' own skills or file paths.
