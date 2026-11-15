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
