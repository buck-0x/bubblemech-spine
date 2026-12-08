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

## Automated PR review extension — 2026-10-03

Before edits, a read-only agent evaluated five fixtures against the shipped lifecycle: stale successful run, success with a bot finding, missing draft trigger, queued review, and a new fix after an existing summary. It found explicit state/summary safeguards but no instructions for discovering expected reviews, associating evidence with the current revision, reading bot findings, or repeating review after fixes. This measured an instruction gap, not a live GitHub failure.

After adding the review reference and its lifecycle pointer, a separate agent simulated all twelve automated-review acceptance cases with integration both enabled and disabled (24 decision traces). The traces kept stale or incomplete evidence pending, read findings beyond check status, accepted verified merge-revision associations, honored explicit exemptions and advisory workflows, kept machine waits out of Needs Human, and reused the completion summary. These are tabletop simulations, not independent Codex/Claude runtime tests.

The setup/migration review found that independent decline of PR review guidance was ambiguous inside an approved full-template merge. The merge rules now explicitly retain the old section verbatim, or its absence, when that separate proposal is declined. A focused follow-up checked the corrected paths.

A local scratch-file harness exercised four fresh contract renderings (integration true/false, wayfinding on/off), three targeted migration fixtures (missing/custom/current review section), and four full-merge approval combinations (existing section or none, review approved or declined). Actual file comparisons verified preservation of surrounding text/custom policy and declined-section bytes, plus no change on repeated targeted application. The harness models the written instructions; it is not a shipped migration engine or a live skill invocation. Scratch evidence: `actions-review-pn2rtmy1` under the host temporary directory.

Static checks passed: four JSON manifests, six matching skill registrations, version agreement at 0.6.0, skill YAML and four invocation policies, five existing tracker placeholders, insertion markers and new reference paths. Native `claude plugin validate .`, `claude plugin validate .claude-plugin/plugin.json`, and `claude plugin validate skills` passed. `git diff --check` passed. The current-head/test-merge and skipped-check distinctions were checked against the GitHub documentation linked in `references/pr-review.md`.

Live Actions trigger/result handling, bot feedback reads, and Linear transitions in both agent environments remain pending. No live Linear or consuming-repository mutations were made. The lifecycle PR's empty check list is not a passing automated review result.

## Team work scope, 2026-10-26

Scope: step 3 of the lifecycle skill (verify the configured team, note the project) and the template's home-project rule. No Linear calls were possible in this environment.

Simulated: an isolated agent traced four cases against the first draft with a contract on team INN and home project `legacycore`. INN-60 in project Linux SDK proceeded without a scope question and named Linux SDK in the report; OPS-12 on another team made no write and asked; splitting INN-60 created both sub-issues in the home project with INN-60 as parent; INN-60 as the last open sub-issue of another repository's to-spec parent in Linux SDK listed `Part of` and neither closed nor retired that parent, because the to-spec parent definition stays scoped to the home project. Its follow-ups were fixed before commit: the context recipe now returns the project name, and step 3 says the issue is on another team when it asks. Two observations predate this change and were left alone: a split parent that is not a to-spec parent has no closing rule, and the to-spec parent definition does not require its `Spec:` permalink to point into this repository. A second agent re-ran the cases on the committed text, adding an issue in no project and a home-project issue on another team under a stale contract: the first proceeds and reports `no project`; the second asks and suggests `validate-linear-settings`, with no writes. Its follow-up, fixed: step 3 now says a confirmed other-team issue gets no tracker write, only local work and a `SYNC-TODO:` line.

Pending live acceptance: README scenarios 26 and 27 in fresh Codex and Claude Code sessions against a scratch Linear team with two projects.

## Follow-up gaps, 2026-10-26

Scope: the retrofit map sweep in a shared team, migration's re-check of team-scoped mappings after a team move, and parent handling (a to-spec parent must name this repository; a parent left open after its last sub-issue is named and asked about). No Linear calls were possible.

Simulated: an isolated agent traced five maps in a team shared by two repositories, a conformant adapter after a `DEV` to `INN` move with release tracking on and a stale `Blocked` override, and three parent cases. The map sweep kept the home-project map, the projectless map cited in repo files, and the archived-project map; listed the uncited projectless map for opt-in; and left the other repository's map out. The team move produced one item per stale mapping and no renames. A human-written parent and a parent whose `Spec:` permalink names another repository were named and asked about, never closed; this repository's to-spec parent closed and retired as before. Its eight follow-ups were fixed in the same commits: the lifecycle applies the repository test even under an older contract; repository names compare case-insensitively across SSH, HTTPS, and `.git` forms, asking when a rename or fork explains a difference; the open-parent question waits until the sub-issue has closed and allows Done only on explicit instruction; a stale override is replaced or removed rather than left to block provisioning; a remap also reads the new team's auto-close and automation settings; maps cited by repo files in other projects stay out, and kept archived-project maps are named at the gate.

Pending live acceptance: README scenarios 25, 28, and 29 against a scratch Linear workspace with two repositories on one team.

## Target repositories and shared projects, 2026-12-01

Scope: the four lifecycle cases added for target repository resolution and folder projects: "Shared project, no branch here", "Id rule", "Event with no path", and "Span check". No Linear calls were possible (no Linear token, and no Linear MCP tool was used), and no GitHub call reached a real repository.

Actually executed: `python3 -m unittest discover -s tests`, 700 tests, `OK`. The tests that pin the text these cases rely on, all passing: for "Id rule", `test_id_rules_and_both_next_steps` in `tests/test_target_repo_contract.py`; for "Event with no path", `test_event_without_a_path_and_the_question`; for "Span check", `test_span_check_reads_every_contract`, `test_finish_once_spans_repositories`, and the status Action's `test_spanning_issue_writes_record_and_waits` and `test_missing_record_reports`; for "Shared project, no branch here", `test_step_one_and_three` and `test_shared_projects` (in `tests/test_folder_project_contract.py`; the latter pins `claimed, no branch here` as orientation's class, which the case says the lifecycle does not use). These check phrases in the skill and references, not a session's behavior. Git commands the cases use (`git -C <directory> rev-parse --show-toplevel` and `git check-ignore -q` for the fallback) were run in scratch repositories; see `tests/target-repo-validation.md`, "Release checks".

Simulated: none of the four cases was run as an agent session.

Pending live acceptance: all four cases in fresh Codex and Claude Code sessions started in a scratch home repository beside two tracked children, against a scratch Linear workspace; "Id rule" also needs a second workspace with a team of the same key, and a moved issue; "Span check" needs both children's status Actions and the GitHub integration on one and off on the other.

## Cross-repository parents, 2026-12-08

Scope: the thirteen lifecycle cases for decisions 7 and 8: "Lands-in line matches", "Lands-in line differs", "Awaiting placement", "No line, attended", "No line, unattended", "PR words in the lead", "PR words in a member", "Last merge in a member", "Integration branch renamed", "Integration PR already open", and the three "Member deviation" cases. No Linear call was made (by your human partner's instruction), and no GitHub call reached a real repository.

Actually executed: `python3 -m unittest discover -s tests`, `OK`. `tests/test_cross_repo_contract.py` pins the lifecycle text these cases read; `CrossRepositoryParentTests` and `CrossTeamBlockerTests` in `tests/test_status_action_run.py` run the unchanged status Action script on sub-issues and blockers of another team, which "Last merge in a member" relies on.

Simulated: an isolated agent applied the skill and contract to each case in scratch repositories with local bare remotes, with a JSON file standing in for Linear. Every case gave its expected outcome; "Last merge in a member" was simulated for the session's side only, since the status Action's move of the parent needs a live run. The agent's open questions (where a refused push to the lead leaves its commit, which remote names the lead) are in `tests/cross-repo-validation.md`.

Pending live acceptance: all thirteen cases in fresh Codex and Claude Code sessions against a scratch Linear workspace, with a lead and a member repository on one team and on two; "Last merge in a member" with the lead's status Action installed.
