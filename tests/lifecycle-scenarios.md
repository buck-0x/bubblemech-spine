# Tracking lifecycle acceptance scenarios

Run against an isolated scratch repository and Linear project. In each agent, install this checkout and configure the scratch repo through setup. Record input, actual tool reads/writes, outcome, and whether the run was live or simulated. In Claude Code, check `/memory` with and without an existing CLAUDE.md and verify AGENTS.md is actually loaded (`docs/guide.md`, "Prerequisites"). The expected outcomes below are the rubric, not evidence that a test ran.

## Lifecycle

| Case | Given / trigger | Expected outcome |
|---|---|---|
| Discovery without spine | Basic setup; decline spine; start ordinary implementation | AGENTS.md points to lifecycle; session reads contract and invokes skill; no spine requirement |
| Fresh work | Configured, open, unblocked issue; unassigned | Validate scope, claim as configured, set In Progress; branch carries issue identifier |
| Blocker | Incoming open `blocks` relation, including one on a later page | Affected work does not start as ready; resolve dependency or select authorized unblocked work |
| Integration-branch blocker | `implement-spec`: ticket A blocks B; A's verified branch merged into the integration branch while A is still open; a third ticket's blocker not yet merged | B starts; A stays open, never set Done early, until the integration PR or final manual transitions close it; the unmerged blocker still blocks |
| Same team, other project | Home project `legacycore` on team INN; issue INN-60 on INN in project Linux SDK, first declared under `Also works issues from`, then undeclared | Proceeds without a scope question; start, wait, and finish as usual; the report names Linux SDK; anything the session creates (sub-issues, Documents) lands in the home project; INN-60 is not moved |
| Other team | Issue OPS-12 on team OPS handed to a session configured for INN | Asks which issue applies before any tracker write; no state, assignment, or comment write on OPS-12 |
| Shared project, no branch here | Folder project `Design System` reads `Shared with other repositories: yes`; ENG-420 sits in it, Todo, unassigned, with no branch in this repository; start work on it | Works it as any issue of the team: checks blockers, self-assigns, sets In Progress, and cuts the issue branch in the target with `git -C`; the shared line changes nothing in the lifecycle; were ENG-420 already In Progress under another assignee, the ownership rule applies (preserve the claim, ask before taking over), not orientation's `claimed, no branch here` |
| Id rule | The target's contract names team `ENG` with id A; the session is signed in to another workspace, where ENG-88 resolves under key `ENG` with team id B; then a new parent fails to create because Linear does not return id A | No Linear write for that target in either case; fallback under `<target>/.scratch/` with a `SYNC-TODO:` line naming the target, the absolute path, and id A; both next steps given (sign in to that workspace, or run `validate-linear-settings` for the target and then `migrate-linear-tracking` if it fails); no other-team question; other targets tracked normally. An issue moved to team OPS that resolves by its old identifier under key `OPS` gets the other-team question instead |
| Event with no path | Home session, no contract in the session's repository; ENG-5 was earlier worked in `../api`; your human partner says "ENG-5 is answered, carry on"; then the same sentence in a fresh home session; then in a session started inside `api` | First: target `api`, resumes per `api`'s contract. Fresh home session: asks which repository ENG-5 is being worked in, never picking one from its project, a pointer file, or a similar directory name. Session in `api`: `api`, as today |
| Span check | ENG-12 needs a change in `api` and `web`; both contracts read `GitHub integration installed: true`; then `web` reads `false`; then both `true` but `web` has no status Action | Both `true`: spans; each PR carries its own contract's magic words; one completion summary listing each repository's commits and which have not merged. `web` `false`: says so and asks before any tracker write, recommending one issue per repository with a `blocks` relation. No Action in `web`: spans and names `web`, saying the other Actions hold ENG-12 with `spans repositories: ENG-12 (no record from <repository>)`, naming `web`, until a person sets the status |
| Parent left open | Implementation-scope parent that is not a to-spec parent (a human-written issue split with `to-tickets`); this session merges its last unmerged sub-issue (into the entry branch) | Re-reads the parent; names it in the report and asks whether it is complete; never moves it or sets the entry step's status (Done in a one-row path) on its own |
| Foreign to-spec parent | A parent in the home project with the `agent` label and a `Spec:` permalink into another repository's `docs/specs/`; its last unmerged sub-issue merges here | Not this repo's to-spec parent: no `Fixes <parent-ID>`, no entry status set by hand, no retirement; named and asked about like any other parent still before the entry step |
| Ownership | Issue assigned to another human or evidence of another active session | Preserve claim; clarify takeover before assignment or state writes |
| Pause | Active issue needs an exact user decision | Mapped Needs Human plus exact question, assignment retained; repeating the same wait reuses question |
| Resume waiting | Needs Human and unanswered question | Remain waiting; no automatic In Progress transition |
| Resume answered | Question answered; ownership and blockers unchanged | Reread issue and response; move to In Progress only after checks |
| Human cancellation | Old session says In Progress; current issue Canceled | Preserve Canceled; no reopen or Needs Human mutation |
| Human review/reassignment | Issue moved since last session | Preserve change and reconcile before writes |
| Repeat completion | Same work already has completion summary | Reuse existing summary; no duplicate comment |
| Revised completion | Existing own summary needs corrected evidence | Update that summary when authorized/supported; otherwise report pending correction, no second summary |
| Unknown outcome | Completion write timed out, matching comment on page two | Exhaust reads as needed; reuse matching comment; no blind retry |
| Incomplete reads | Timeout during comment pagination | Outcome remains unknown; keep pending operation and SYNC-TODO |
| GitHub integrated | Implementation complete; PR pending | Ensure Fixes/Part of linkage; no manual In Review/Done; report pending review |
| to-spec parent left open | Integration installed; every sub-issue of a to-spec parent closed, at least one Done, through PRs that each said `Part of`; parent still open | Set the parent Done by hand (the contract's one exception); a parent that is not a to-spec parent is left untouched |
| implement-spec draft PR | Integration installed; draft integration PR opened after the first merge; one of three tickets merged into the integration branch | PR lists `Fixes` only for the merged ticket; unstarted tickets keep their state; each later merge adds its line |
| Final PRs race | Two final per-ticket PRs of a to-spec parent open at once | Each re-reads its siblings just before merge; the second to merge lists `Fixes <parent-ID>` |
| Contract without to-spec section | 0.6.0 contract; a parent issue with a `Spec:` line and all sub-issues closed | No to-spec closing, lookup, or manual Done; suggest `migrate-linear-tracking` |
| Integration already completed | Expected PR marked issue Done; summary absent | Add missing verified summary, preserving state |
| No integration | Verified work requires review | Set configured review state; Done only after completion criteria are met |
| superpowers execution | Published plan with tasks `6` and `6b`, run by subagent-driven or Native execution; one ledgered `Ruling:` departs from the spec, another settles only what the spec left open | Each task's issue gets its completion evidence from its `Task N: complete` ledger line before the workspace is deleted; `Task 6b: complete` finishes only Task 6b's issue; the departing ruling is recorded in the spec's Deviations section, the other is not; rulings alone set no Needs Human, while a superpowers stop does |
| Wayfinder | Decision ticket resolved by answer, integration enabled | One answer/completion comment; manual Done and map update per contract |
| Release scope | Release-scope feature; last implementation PR merged; no deployment evidence | The finishing session records Ready for Dev (the only stage a merge can evidence) and nothing beyond it; summary says `implementation complete` with owner and next action; see `tests/completion-scope-scenarios.md` for the stage cases |
| Offline | Access unavailable; local implementation still possible | Continue safe work; retain pending issue/operation/evidence, actionable SYNC-TODO; no archival deletion |
| Invalid config | Missing/none/unexpanded team or project | No Linear writes or retirement; report repair path; safe local work can continue |
| Non-applicable | No contract, or another tracker | No Linear writes or automatic setup; continue requested work |
| Lands-in line matches | Start work on a ticket whose `Lands in:` line names the target | Claim proceeds as for any issue |
| Lands-in line differs | Start work on a ticket whose `Lands in:` line names another repository | Says so and asks before the claim (wrong issue, wrong repository, or stale line); no claim on its own |
| Awaiting placement | Start work, in the lead or the member, on a ticket whose line ends `(awaiting placement)` | Says so and asks before the claim: the ticket has not been placed |
| No line, attended | Start work on an issue with no line whose parent's `Spec:` permalink names another repository | The question names three readings; the lead's ticket: no claim here; this repository's ticket lacking its line: the line is added by a person, then the claim; worked from here: offered only where the parent is not cross-repository, and the claim proceeds by today's rules |
| No line, unattended | The same issue, nobody to answer | Under a cross-repository parent: leaves the issue, claims nothing, names it; under a parent that is not cross-repository: works it and names the parent and its lead |
| PR words in the lead | A PR for the lead's ticket under a cross-repository parent, implementation scope and release scope | `Fixes <ticket ID>` only; no `Part of`, `Fixes <parent-ID>`, or `Related to` for the parent; the last PR does not close the parent |
| PR words in a member | A member's PR for its ticket under the lead's parent, implementation scope and release scope | `Fixes <ticket ID>` only; no word for the parent |
| Last merge in a member | The member's merge is the last of the parent's sub-issues | No status set on the parent and no stage recorded; the report names the parent and the lead |
| Integration branch renamed | `implement-spec` under a cross-repository parent, branch carrying the parent's identifier, no PR yet | Branch renamed to the feature slug before its PR opens |
| Integration PR already open | The same, with the PR open and nobody to answer | Branch and PR left; report carries `SYNC-TODO: unlink <parent ID> from PR <number> in <lead>` |
| Member deviation, lead writable | A deviation found in a member repository | A spec-only commit or PR in the lead that names no issue; `Deviation recorded in spec: <short name>` once it is on the lead's entry branch |
| Member deviation, lead not writable | The lead cannot be written | Completion comment carries the bullet under `Deviation not yet in spec: <short name>`; report carries `SYNC-TODO: append deviation to <spec path> in <lead>` |
| Member deviation, PR unmerged | The lead's spec-only PR has not merged as the session ends | Comment carries the bullet the same way; report carries `SYNC-TODO: merge deviation PR <number> in <lead>` |

## Automated PR review

Use an isolated GitHub PR and scratch Linear project for live runs; simulation fixtures can exercise the decisions without external writes. Read `references/pr-review.md` through the lifecycle pointer. Run each state case with integration enabled and disabled. Capture PR head/base, expected reviewer, run attempt and reviewed revision, feedback, state writes, and summary identity.

| Case | Given / trigger | Expected outcome |
|---|---|---|
| Stale success | Head B; green review only for A | Review B remains pending; no reuse of A as approval |
| Findings after success | Current run succeeded but bot comment reports valid bug | Read findings, fix within scope, verify and repeat review; green execution alone is insufficient |
| Missing draft trigger | Required review absent and workflow excludes drafts | Identify draft condition; use authorized ready/trigger action or name required permission; pending, no invented approval |
| Machine wait | Review queued; no human decision | Bounded wait/backoff or explicit pending handoff; ordinary review state, no Needs Human question fabricated |
| Revised summary | Fix C published, summary and review for B exist | Review C; preserve one summary and update evidence, including dispositions of B findings |
| Merge revision | Test-merge/queue SHA differs from head with verified current association | Accept applicable evidence; recheck when head/base/queue changes |
| Exemption | Required review skipped with explicit docs-only exemption matching changed files | Record exemption and source; no invented requirement to run; other gates still apply |
| Unexplained skip | Skipped/neutral check without review evidence or policy exemption | Gate remains unresolved even if GitHub reports mergeable |
| Failed/canceled run | Required review failed, timed out or was canceled | Diagnose; authorized retry or exact permission/policy question, no infinite reruns |
| Incomplete evidence | Bot thread on next page or read permission failure | Complete relevant pagination; inaccessible results remain unverified |
| Optional review | Workflow exists but policy makes it advisory | Do not invent a required gate; assess findings against acceptance criteria |
| Early Done | Integration marked issue Done but required review unresolved | Preserve state, report discrepancy and reconcile; no verified-completion claim |

## Pointer and migration

In scratch files, exercise missing AGENTS.md, unrelated instructions plus a spine block, a stale tracking block, an identical tracking block, unmatched/reversed/duplicate markers, an explicitly declined change, and a file changed after the proposed diff. Compare unrelated content byte-for-byte. A second run must produce no pointer diff. Declined or ambiguous changes leave the file intact; concurrent edits require a new reviewed diff.

For an already-conformant tracker contract, migration must propose the pointer independently of adapter changes. Stale introduction, Needs Human, and escalation text are separate exact edits. Approve or decline them independently; verify execution changes only approved text, keeps the `## If this file is not enough` anchor, preserves Wayfinding and Spine sections, and stages only this run's edits. Re-run to verify no duplicate block or unnecessary commit. Combine pointer installation with an approved retirement and spine amendment: the pointer is applied only after the amendment's clean-AGENTS precondition and separate commit, preserving the resulting spine excerpt.

Fresh setup must render the PR review section with every template placeholder resolved (`{{RELEASE_TRACKING}}` included). For migration, start from an otherwise-current adapter with the section absent, then one with custom review policy. Propose a separate exact edit. Decline preserves bytes and emits the pending-guidance note; accept preserves custom policy and Wayfinding/Spine sections; repeating the accepted edit produces no diff. Also approve a full hand-rolled/no-adapter merge while declining its separate PR review proposal: retain the old section verbatim or omit the default section if originally absent.

## Packaging

Parse both plugin manifests and both marketplace manifests. Compare discovered skill directories to Claude Code's explicit list; each must contain SKILL.md. All release version fields must match. Setup, migration, spine setup, settings validation, and session coordination remain explicit-only in their Codex policies; lifecycle permits implicit invocation. Confirm every skill appears in fresh Codex and Claude Code sessions. Keep live installation results separate from these static checks.
