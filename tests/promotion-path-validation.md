# Promotion path validation record

Date: 2026-11-04. Release 0.9.0 (the status Action and the promotion path, phase 1). Branch `brad/auto-close-issues-merge-471789`, run from the repository root at the state committed as `chore: release 0.8.0 with the status Action`; the version became 0.9.0 when main's 0.8.0 (#15) was merged in on 2026-11-12, and the checks below were not rerun under that name except where a later line says so. The scenario map is `tests/promotion-path-scenarios.md`; the design is `docs/specs/2026-10-27-promotion-path-design.md`.

Nothing here touched a live Linear workspace, a live GitHub repository, or Codex. Static review and the unit tests do not establish live behavior; the checks that need those are listed at the end.

## Commands run

1. `git diff --check main...HEAD` (the local `main`): no output, exit 0. `git diff --check` on the working tree: no output, exit 0.

2. Manifest parsing:

   ```
   for f in .claude-plugin/plugin.json .codex-plugin/plugin.json .claude-plugin/marketplace.json .agents/plugins/marketplace.json; do python3 -m json.tool "$f" >/dev/null && echo "ok $f"; done
   ok .claude-plugin/plugin.json
   ok .codex-plugin/plugin.json
   ok .claude-plugin/marketplace.json
   ok .agents/plugins/marketplace.json
   ```

   Versions: `.claude-plugin/plugin.json`, `.codex-plugin/plugin.json`, and both version fields of `.claude-plugin/marketplace.json` read `0.9.0` (were `0.8.0` after the team-scope release, #15; this branch first bumped `0.7.0` to `0.8.0` and moved to `0.9.0` when merging main). `.agents/plugins/marketplace.json` carries no version field, so nothing there was bumped; `PackagingTest.test_codex_marketplace_parses_and_carries_no_version` pins that.

3. `python3 -m unittest discover -s tests`: `Ran 504 tests in 40.881s`, `OK`. This includes `PackagingTest` in `tests/test_promotion_path_contract.py`: manifest versions, the README "writes no releases" sentence, the README pointers to this file and the scenarios file, 39 tagged scenarios whose named tests all exist, scenario 27 tagged `phase 2`, the commands recorded below, the powertrain example's conditional merge-to-Done sentence, and no em dash in the two new files.

4. `claude plugin validate .` (Claude Code 2.1.316): `Validation passed`. It printed two directory-profile notes that do not change the result: `ICON_MISSING` (the plugin has no icon) and `ARCHIVE_OS_METADATA_FILE` for `docs/.DS_Store`. `git ls-files docs/.DS_Store` prints nothing and the file is ignored by the global gitignore, so it is not part of the repository.

5. Placeholder check: `grep -rn '{{[A-Z_]*}}' templates/ | sort`. Setup's substitution list (`skills/setup-linear-tracking/SKILL.md`, "Write the config files": "all seven placeholders") is `{{TEAM_KEY}}`, `{{TEAM_ID}}`, `{{PROJECT_NAME}}`, `{{PROJECT_ID}}`, `{{GITHUB_INTEGRATION}}`, `{{RELEASE_TRACKING}}`, `{{DEFAULT_BRANCH}}`; all seven occur in `templates/issue-tracker.linear.md` and no other placeholder does. Matched elsewhere in `templates/`, none substituted by setup:

   | File | Placeholder | Substituted by |
   |---|---|---|
   | `templates/spine.md` | `{{PROJECT_NAME}}`, `{{DATE}}`, `{{LINEAR_PROJECT_URL}}` | `setup-spine` (step 1) |
   | `templates/spine-log.md` | `{{PROJECT_NAME}}`, `{{DATE}}` | `setup-spine` (step 2) |
   | `templates/spine-block.agents.md` | `{{VERSION}}`, `{{P_LINES}}`, `{{C_LINES}}` | `setup-spine` (step 3) and `amend-spine` (block regeneration) |

   Allowed: these are the spine files' own placeholders, rendered by the spine skills, not by setup, and a configured repository gets the spine files only when it opts in. `templates/status_action.py` and `templates/status-action.yml` contain no `{{...}}` placeholder; the workflow's branch and tag filters are rendered by `status_action.py --render-workflow` from the contract, not by substitution.

## Needs a live workspace, a live repository, or Codex

Unit tests cover the script against stubbed Linear and GitHub responses and fixture Git repositories, and the contract tests are phrase-level checks. These remain, and are the spec's "Open before building" items plus the carried-over assumptions:

- Linear token revocation: whether `/oauth/revoke` revokes a client-credentials token (decides the token budget), and the client-credentials token and revoke request shapes.
- `IssueHistory`: whether `createdAt`, `fromState`, and `toState` give each status change as the hold read needs, and whether GitHub-driven changes carry `botActor.type = 'github'`.
- Attachment scope and replacement: whether `issues:create` allows creating and updating an attachment by URL (if not, the app needs `write`, which widens what a leaked secret allows), and whether creating again with the same URL replaces the earlier one.
- PR attachment fields: the field names (`PR_ATTACHMENT_FIELDS` in `templates/status_action.py`: `status`, `mergedAt`), whether each says open, merged, or closed, and whether it closes or only contributes to the issue (the spanning hold cutoff counts every linked PR's merge until one is confirmed).
- Whether Linear returns the to-spec `Spec:` line as a bare URL or a markdown link (`is_to_spec_parent` matches the bare form).
- The not-found and forbidden error shapes from `team(id:)` and `issue(id:)`, and whether `team(id:)` accepts the id setup stores.
- The GraphQL variable types in the client's queries, and the query complexity of the issue listings.
- Whether Linear keeps `- [x] Ready for Dev:` verbatim in a description.
- Whether repository names in PR attachment URLs match `GITHUB_REPOSITORY`'s case (compared exactly).
- That `merge_group.base_ref` arrives as `refs/heads/<name>` and `repository.default_branch` is present in the `merge_group` payload.
- The Loops query fields (`enabled`, `triggerType`, `team`), which are guessed.
- Live GitHub trigger behavior: `workflow_run`, tag, and release events start runs, and workflow display names match.
- A live repository with the Action installed: scenarios 2, 3, 18 to 22, 25, 26, 34, 35, 37, and 38 end to end, and the setup and migration skills run in both agents (README acceptance scenario 30, and the Codex packaging checks).
- Phase 2, not built: session-side reconciliation before decisions at Start and Resume, orientation's "Awaiting promotion" and warnings, and the optional link check (scenarios 15 in part, 25 in part, and 27).

Rerun on 2026-11-13 after merging main (#15) and the parent fixes from five reviews: `python3 -m unittest discover -s tests` ran 560 tests, `OK`. Rerun on 2026-11-15 after the sixth review's fixes: ran 565 tests, `OK`. Rerun on 2026-11-15 after the seventh review's fixes: ran 570 tests, `OK`; `git diff --check` clean; all four manifests parse; `claude plugin validate .` passed. No live check has run since the list above.

## Live run, 2026-11-17

Scratch repository `buck-0x/linear-tracking-scratch` with the rendered contract, workflow, and script from this branch at 2da2eba; Linear team PER (private) with a two-row path (`staging` In Staging, `main` In Main) and a `v*` tag release row (Done); release tracking on, Ready for Dev mapped; status driver `action`, GitHub integration off. Issues: PER-26 (`scope:release` parent with a release evidence block), PER-27 (its sub-issue), PER-28 (hotfix).

Confirmed:

- Client-credentials token: issued with scope `issues:create read`, 30 days. `/oauth/revoke` returns `{"success": true}`; the token still works immediately after, and returns 401 `AUTHENTICATION_ERROR` 30 seconds later. Revocation works, with a short propagation delay.
- Private teams: a client-credentials app sees only public teams until it is installed once through the OAuth consent flow with `actor=app` (no installation is created by minting tokens). Before install, `team(id:)` for PER gave `Entity not found: Team` (classified not found). After install, `team(id:)` accepts both the stored UUID and the key `PER`.
- Linear's app form requires a redirect URL even for client credentials; the install flow above uses it once and nothing else does.
- Feature PR #1 (`Fixes PER-27`, squash into `staging`): the push run set PER-27 In Progress to In Staging and recorded PER-26's Ready for Dev (line ticked with `PER-27 (PR #1, merged 2026-11-17)`, status Todo to Ready for Dev; every other description line unchanged). Linear stores the tick as `[X]`, not `[x]`, and strips a trailing space after `Ready for Dev:`; the script's `[xX]` match reads both.
- Promotion PR #2 (`staging` into `main`, merge commit): PER-27 In Staging to In Main.
- Tag `v0.1.0-rc1` started no run (`!*-*`); tag `v0.1.0` set PER-27 In Main to Done. PER-26, release scope, was left at Ready for Dev.
- Hotfix PR #3 (`Fixes PER-28`, squash into `main`): PER-28 In Progress to In Main. Squash back-merge PR #4 (`main` into `staging`): run succeeded with no changes. Tag `v0.1.1`: PER-28 to Done. A `workflow_dispatch` run afterwards succeeded with no changes, as did an earlier dry run.
- `IssueHistory` gives `createdAt`, `fromState`, and `toState`; the app's changes carry `actor` (the app user, `app: true`) and `botActor: null`.
- Attachments with `issues:create`: `attachmentCreate` succeeds; creating again with the same URL on the same issue returns the same attachment id with the new subtitle and metadata (replace, not duplicate).

Found:

- Linear merges consecutive status changes by the same actor into one `IssueHistory` entry: PER-27's three app moves over about 90 seconds read as one entry `In Progress -> Done` with `createdAt` at the first move and `updatedAt` at the last. The hold read uses `createdAt`, so a merged entry whose last change falls after the evidence merge is dated before it, and a run of same-actor changes that ends where it started (for example In Progress to In Review and back) reads as no change at all. Fixed: entries are now dated by `updatedAt`, the lookback window starts from `createdAt`, and an entry that ends where it started holds below the evidenced step; a merged entry whose net direction is forward but whose last change was backward still reads as forward. Rerun after the fix: `python3 -m unittest discover -s tests` ran 574 tests, `OK`. The fixed script, run in the scratch repository with PER-29 at In Staging so the lookback window reads its history, succeeded with the `updatedAt` query (2026-11-23).

Not run live: GitHub-integration `botActor.type`, PR attachment fields, `merge_group` and `workflow_run` payloads, Loops fields, the to-spec `Spec:` line form, spanning issues across repositories, and the setup and migration skills.
