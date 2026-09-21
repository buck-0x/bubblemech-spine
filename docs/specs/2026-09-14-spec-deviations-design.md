# Spec Deviations: Keeping the Archived Spec Honest

**Date:** 2026-09-14
**Status:** Approved; superseded in part by `docs/specs/2026-09-20-project-spine-design.md` (retirement flow: a spine amendment commit sits between the reconciliation commit and Document creation when the repo has a spine); superseded in part by `docs/specs/2026-09-20-require-project-design.md` (decision 8's last sentence and the ordering guarantees' final clause: the `none`-project case no longer exists)

## Problem

The retirement lifecycle (`docs/specs/2026-08-28-spec-plan-retirement-design.md`) archives a spec's full body as a Linear Document when its plan's parent issue reaches Done. The spec is written and frozen at brainstorm time, before planning and implementation. By retirement, the build has usually departed from it: a decision was made differently, a section was never built, a capability shipped with no spec basis. The archived Document then presents pre-build intent as if it were the design that shipped, and the ledger header's promise of "historical design rationale" is quietly wrong.

Two constraints from the retirement design still hold and shape the fix:

1. An in-flight spec's single source of truth is the repo file; nothing about it is copied to Linear until retirement.
2. The spec must not be rewritten to match the build. Specs are uniquely good at recording why decisions were made; PRs and commits already record what shipped. Rewriting loses the rationale.

## Decisions

1. **The archived Document represents original intent plus deltas.** The approved design sections stay frozen verbatim. A `## Deviations` section appended to the spec records where and why the build departed. Both intent and reality survive.
2. **Deviations are captured continuously, then reconciled at retirement.** A session records a deviation at the moment it knowingly departs from the spec while working a sub-issue. The entry is appended on that sub-issue's branch and rides its PR (or its commit, without PRs), so parallel sub-issues never race on main; conflicts are append-only bullets and trivial to merge. At retirement, the retiring session also performs a reconciliation pass over the sub-issues' evidence to catch anything unrecorded. Continuous capture is the primary source; the pass is the safety net.
3. **The record lives in the spec file.** The `## Deviations` section is the spec's last section and the only part of an in-flight spec a session may edit, apart from the header block (title, Date, Status, and any superseded-in-part annotation, which this repo's convention already edits). It is created on first need, never at brainstorm time; an empty section invites filler. The working sub-issue's completion comment gets one pointer line (`Deviation recorded in spec: <short name>`) so the Linear side is not blind, but the file is the record.
4. **Threshold: decision-level, plus dropped and added scope.** Three entry kinds:
   - **Changed:** the build contradicts something the spec states as a decision, requirement, interface, or scope boundary.
   - **Dropped:** a spec item that shipped nowhere. A sub-issue closed as Canceled is always a Dropped candidate.
   - **Added:** a shipped capability with no spec basis.
   Implementation details the spec never pinned down (file names, internal helpers, test structure) are not deviations. Dropped and added are called out because nothing in the code points at them; they are the deviations most often missed.
5. **Every entry cites its evidence:** the issue identifier and the PR or commit SHA. Entries written during the reconciliation pass carry a trailing `(reconstructed at retirement)` so a later reader knows the rationale is inferred from evidence rather than captured live.
6. **Silence is not a claim.** If retirement finds no deviations, the section is still written, with the single line `None recorded; reconciled against all sub-issue evidence at retirement.` An absent section is exactly the ambiguity this design removes.
7. **The Document opens with a preface** stating the approval date, that the Deviations section records departures, and that the parent issue and its PRs or commits are authoritative for what shipped. When Changed or Dropped entries touch a majority of the spec's numbered decisions (or of its top-level sections, when it has no numbered decisions), the preface gains one line: `Substantially diverged; read the Deviations section first.` Frozen sections are never rewritten. The preface appears on every Document form, full-body or summary.
8. **Oversized specs keep the Deviations section verbatim.** When the Document holds a summary plus permalink instead of the full body, it still carries the preface and the full `## Deviations` section unsummarized. The existing rule "never a partial body" is reworded to "never a partial copy of the frozen sections"; the Deviations section is the one part that is always copied whole. When the project is `none`, no Document exists and the ledger's permalink to the spec's last version is the archive.
9. **Migration reconciles in two tiers.** Completed plans found at inventory predate this rule. Migration creates most sub-issues itself, in Done, with no PR or SHA evidence, so a real reconciliation pass is possible only when dedup matched pre-existing issues that carry PR links or completion comments. The opt-in retirement line item names its tier in the manifest:
   - Every one of the plan's tasks dedup-matched a pre-existing issue that carries PR links or completion comments with commit SHAs: full reconciliation pass as at go-forward retirement. A partial match is the other tier.
   - Otherwise: append the line `Not reconciled: migrated from file-based tracking without PR or commit linkage; treat the design above as pre-build intent.` to the `## Deviations` section, creating it if absent and keeping any existing entries. Never write `None recorded` from silence.
   In both tiers, when the pass changed the file, it is committed alone (`chore: reconcile <feature> spec deviations`) before the migration commit that deletes it, and the ledger permalink pins that SHA; otherwise the edit would be lost with the deletion. When nothing changed, no commit is made and the permalink pins the last commit that touched the spec.
10. **The rule lives in the issue-tracker adapter**, alongside the retirement rule it extends. Superpowers' own skills are untouched; brainstorming never sees the section because it is created after approval.

## Deviations section format

```markdown
## Deviations

Departures from the design above, recorded as they happened. Each entry
names what the spec said, what was built instead, and why.

- **Spec section 3, retry policy.** Spec: exponential backoff with jitter. Built: fixed 2s retry, three attempts. Why: the upstream API rate-limits per minute, so jitter bought nothing. Issue: ENG-142, PR #88.
- **Dropped: spec section 5, CSV export.** Not built. Why: deferred to a follow-up after the customer withdrew the requirement. Issue: ENG-150 (closed as Canceled).
- **Added: bulk-delete endpoint.** No spec basis. Why: needed for the migration script in ENG-147. Commit 3f9a2c1.
- **Spec section 6, cache TTL.** Spec: 24h. Built: 1h. Why: inferred from PR #93's description citing stale-read reports. Issue: ENG-151. (reconstructed at retirement)
```

## Frozen region and baseline

- **Frozen region:** from the spec's first `##` heading through the line before `## Deviations` (or end of file when the section does not exist). The header block above the first `##` heading is exempt.
- **Baseline:** the last commit that touched the spec file before the parent issue was created, found with `git log --follow -1 --before=<parent createdAt> --format=%H -- <spec path>`, where `createdAt` comes from the parent issue (the GraphQL reference's issue query returns it) and `--follow` keeps history across a rename. If that returns nothing (spec committed after the parent issue existed), fall back to the commit that added the file (`git log --follow --diff-filter=A -1 --format=%H -- <spec path>`). This tolerates review edits made between the spec's first commit and ticket publication, which is this repo's own convention.
- **Check:** at retirement, extract the frozen region from the baseline (`git show <sha>:<path>`) and from the working file with `awk '$0 ~ "^ *(\140\140\140|~~~)" {s=$0; sub(/^ */,"",s); match(s,"^(\140+|~+)"); n=RLENGTH; c=substr(s,1,1); if(!f){f=1;m=n;fc=c} else if(c==fc && n>=m){f=0}} !f && /^## Deviations[[:space:]]*$/{exit} !f && /^## /{on=1} on'`, and compare them with `diff -B` so blank-line-only differences are ignored. The awk program skips backtick and tilde fenced code blocks (a closing fence must match the opening character and be at least as long), so a spec that quotes the `## Deviations` heading inside a fence is not truncated there, and it tolerates trailing whitespace on the real heading; `\140` is a backtick in octal, keeping the program free of literal backticks. The session sanity-checks the working side before reporting: it must stop before the real heading and contain no entries; an unclosed fence is the usual cause when it does not. Any output is reported as `SYNC-TODO: spec frozen region edited mid-flight; baseline <sha>` and is not reverted. The human decides.

## Evidence ladder for the reconciliation pass

For each sub-issue, in order, use the first rung that yields evidence:

1. **PR attachment** on the issue (present when the GitHub integration is installed): read the PR description and diff summary with `gh pr view <number> --json title,body,files`.
2. **Commit SHAs in the completion comment** (the template already requires them): read each with `git show --stat <sha>`.
3. **Neither:** record `Unverifiable: <id> has no PR link or completion comment.` as an entry. Never skip silently.

A sub-issue in Canceled is examined for a Dropped entry regardless of rung; its cancellation is itself the evidence.

## Retirement flow, revised

The reconciliation step is new and ends in its own commit when it changed the file. `<feature>` throughout is the spec's H1 title with any date or "design" decoration dropped, used identically in the Document title, the commit message, and the ledger row. The remaining steps are the existing ones with the permalink rule adjusted.

1. Re-read the parent issue; if any sub-issue is open, do not retire. (Unchanged.)
2. **Reconciliation pass.** Run the frozen-region check. Then, for each sub-issue, gather evidence per the ladder and walk the spec's decisions, requirements, interfaces, and scope items against it for Changed, Dropped, and Added items. Append unrecorded deviations as reconstructed entries. If the section does not exist and nothing diverged, write the `None recorded` line. Commit the spec file alone if it changed; when the pass changed nothing, skip the commit:

   ```bash
   git diff --quiet HEAD -- <spec path> || { git add <spec path>; git commit -m "chore: reconcile <feature> spec deviations"; }
   git push -u origin HEAD
   git log -1 --format=%H -- <spec path>
   ```

   The last command prints the spec's last version, which is the ledger permalink's SHA; it replaces the template's "current HEAD SHA at retirement time". The push matters because the permalink resolves only once the SHA is on the remote, and the retiring branch must merge without squashing (or retirement happens on the default branch) so the SHA survives.
3. Create the Linear Document from the file's full body, Deviations included, opening with the preface. Oversized rule per decision 8. (Extended.)
4. Ledger row, permalink pinned to the spec's last-version SHA. (Adjusted.)
5. Delete spec and plan files; one retirement commit, pushed. (Unchanged apart from the push.)

Ordering guarantees: the reconciliation commit (when one is needed) precedes Document creation, which precedes deletion. A crash after step 2 leaves a committed reconciled spec in the repo; a crash after step 3 leaves a harmless duplicate Document caught by title dedup. Nothing is lost at any point, including for `none`-project repos where step 3 is skipped.

## Architecture

Changed files in the plugin:

- `templates/issue-tracker.linear.md`: new "Recording deviations" section after the working conventions (format, three kinds, threshold, branch-and-PR placement, completion-comment pointer, frozen-region rule); "Retiring specs and plans" gains the reconciliation step with its commit, the evidence ladder, the preface, the reworded oversized rule, and the permalink pinned to the reconciliation commit.
- `references/fundamentals.md`: entity mapping rows note the Deviations section and header block as the permitted mid-flight edits and the retired Document as carrying the section.
- `references/graphql.md`: the issue-by-identifier query returns `createdAt` so the baseline lookup works on the GraphQL rung.
- `references/migrate-superpowers.md`: the two reconciliation tiers for retroactive retirement.
- `skills/migrate-linear-tracking/SKILL.md`: the manifest's retirement line item names the reconciliation tier.
- `README.md`: acceptance tests 8 and 9 extended; tests 10 and 11 added.
- `docs/specs/2026-08-28-spec-plan-retirement-design.md`: annotated superseded-in-part (decision 3's "full body" now includes the Deviations section and preface; decision 6's "never a partial body" reworded; the ledger permalink pins the reconciliation commit).

## Error handling

- Deviation recorded but Linear unreachable for the completion-comment pointer: the file entry is the record; add a `SYNC-TODO:` line to the report.
- Reconciliation finds an unverifiable sub-issue: record the gap as an entry, never skip silently.
- Reconciliation finds substantial divergence per decision 7's criterion: archive as intent plus deltas regardless; add the preface line. Never rewrite frozen sections.
- Frozen region edited mid-flight: flag with `SYNC-TODO`, do not revert; the human decides.
- `gh` unavailable when a PR attachment exists: fall to rung 2 and note `gh unavailable` in the entry's evidence.
- Crash mid-retirement: see the ordering guarantees above.

## Testing

Extends the README acceptance scenarios:

- **Test 8 (retirement, go-forward) gains:** work three sub-issues. On the first, knowingly deviate from the spec and record it on the sub-issue's branch; verify the entry rides that PR or commit, cites issue and evidence, and the completion comment carries the pointer line. On the second, deviate without recording. Cancel the third. Also edit one line inside the frozen region on a branch and merge it. At retirement, verify: a reconciliation commit exists containing one `(reconstructed at retirement)` entry for the second sub-issue and one Dropped entry for the Canceled one; the report carries the frozen-region `SYNC-TODO`; the Document opens with the preface and ends with the Deviations section; the ledger permalink resolves to the reconciliation commit.
- **Test 9 (retirement, migration) gains:** the manifest line item names the reconciliation tier; a completed plan with no dedup-matched issues produces the `Not reconciled` section, not `None recorded`.
- **Test 10, new:** retire a plan with no deviations. Verify the Document carries the explicit `None recorded; reconciled against all sub-issue evidence at retirement.` section.
- **Test 11, new:** retire a plan whose spec is oversized. Verify the Document holds the preface, the summary, the full Deviations section verbatim, and the permalink.

## Out of scope (YAGNI)

- Retroactively adding Deviations sections to Documents already retired before this rule.
- Reconciling migrated plans against git archaeology when no issue-side evidence exists; they are marked `Not reconciled`.
- Any change to how brainstorming or writing-plans produce specs or plans.
- Per-deviation Linear issues, labels, or custom fields.
- Two-way sync of deviations between the file and Linear.
