# Lifecycle validation — 2026-10-01

Scope: local implementation of the 0.6.0 lifecycle skill and setup/migration wiring. No live Linear mutations or plugin installation changes were made.

## Baseline

An isolated agent evaluated the previous instructions before the lifecycle skill existed. It could infer safe behavior, but identified missing procedures for terminal-state resume, completion deduplication, unknown mutation outcomes, and installing an AGENTS.md pointer without a spine. These are instruction gaps, not measured live runtime failures. The existing migration preserved AGENTS.md by leaving it untouched; no destructive rewrite was observed in that baseline.

## Instruction scenarios

An isolated agent simulated eleven cases: canceled resume, repeated completion, page-two comment recovery after timeout, unanswered Needs Human, open blocker, wayfinder completion, invalid project, offline implementation, another owner's issue, integration-driven completion before summary, and required review without integration.

The first pass found conflicting broad Needs Human wording, unclear review-state precedence/summary timing, and insufficiently explicit map-pointer deduplication. After correction, the affected cancellation, blocker, ownership, review, and map-retry cases were rerun with no unresolved contradictions reported. Outcomes preserved human state, avoided duplicate comments/map pointers, and withheld Done while review remained pending.

These were simulated action traces using the written instructions, not actual connector calls or independent Codex and Claude Code runtime runs.

## Scratch-file and Git checks

Actual scratch-file edits exercised:

- Missing-file creation, append preserving unrelated instructions and spine, and stale-block replacement preserving surrounding bytes (including CRLF text).
- Current-block no-op and second-run byte/mtime no-ops after create, append, and replacement.
- Duplicate, unmatched, and reversed markers preserving the file; declined and concurrent-change cases withholding edits.
- Git staging with unrelated unstaged and pre-staged edits. The first migration example incorrectly staged unrelated changes; corrected instructions were rerun in scratch Git repositories. Commits contained only the approved pointer, with unrelated AGENTS.md and NOTES.md edits preserved uncommitted.

An independent diff review found that applying the pointer before a retirement spine amendment dirtied AGENTS.md and violated amend-spine's precondition. Installation now occurs after retirement amendments and before the migration commit, with a fresh diff against the updated spine excerpt.

## Static checks

- Both plugin manifests and both marketplace manifests parse as JSON.
- Six skill directories match Claude Code's explicit registration and Codex's discovery directory.
- Release versions agree at 0.6.0. Setup, migration, and spine setup retain explicit-only Codex policies; lifecycle permits implicit invocation.
- Tracking markers, existing Wayfinding/Spine insertion markers, and the five tracker placeholders remain intact. Current product docs no longer describe the neutral core as unbuilt; historical specs/plans remain unchanged.
- New repository references and whitespace were checked; `git diff --check` passed.
- GraphQL additions were reviewed against [Linear's public schema](https://raw.githubusercontent.com/linear/linear/master/packages/sdk/src/schema.graphql) and [pagination guidance](https://linear.app/developers/pagination). No live schema execution was performed.

## Pending live acceptance

Run `tests/lifecycle-scenarios.md` with a scratch Linear project in fresh Codex and Claude Code sessions. Verify plugin installation/discovery, actual state/comment mutations, access failures and recovery, and full setup/migration execution. Confirm Claude Code loads AGENTS.md with the user's instruction-file settings; README documents the prerequisite. The installed Claude CLI reports 2.1.286, but checking its version does not validate plugin activation.

## Publication recheck — 2026-10-03

Re-ran JSON/YAML parsing, the six-skill registration comparison, four invocation policies, version agreement, and tracker-template rendering with and without wayfinding while leaving the spine optional. All passed. Fresh scratch-file checks passed seven pointer fixtures (missing, append, stale, current, unmatched, reversed, duplicate), preserving unrelated/spine bytes and producing identical content on repeated application. A fresh scratch Git run passed the clean-AGENTS amendment precondition and separate amendment/pointer commits while preserving the amended spine.

Native Claude Code checks also passed:

```sh
claude plugin validate .
claude plugin validate .claude-plugin/plugin.json
claude plugin validate skills
```

These validate the marketplace, plugin manifest, and skill components, respectively; they do not establish runtime activation. `git diff --check` passed. Codex's local plugin CLI exposes installation and marketplace commands but no equivalent validation command; its packaging was checked statically. No consuming repositories or live Linear records were changed. Full cross-app installation/discovery and live lifecycle acceptance remain pending as listed above.

The separate spine-serialization design commits are outside this publication unit. This change does not resolve concurrent spine ID allocation; that remains the sibling design's scope.
