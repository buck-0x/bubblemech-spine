# Promotion path acceptance scenarios

Scenarios 1 to 39 of `docs/specs/2026-10-27-promotion-path-design.md` ("Acceptance"), mapped to the checks that cover them. Run with `python3 -m unittest discover -s tests`; `tests/test_promotion_path_contract.py` (`PackagingTest`) verifies that this file lists 39 numbered scenarios, that each carries a tag, and that every named unit test exists.

Tags:

- `unit: <test name>` means that test exists and exercises the scenario, in whole or in part. Script tests run fixture repositories (merge-commit, squash, and rebase hops) against stubbed Linear and GitHub responses. Tests named from `tests/test_promotion_path_contract.py` and `tests/test_validate_spine.py` for skills, templates, and references are phrase-level checks that the written instructions say what the scenario needs; they do not run a skill.
- `live` means some part rests on a live Linear workspace, a live GitHub repository with the Action installed, or an agent environment, and is checked there, not by the unit tests. A scenario can carry unit tags for its static or stubbed part and `live` for the rest.
- `phase 2` means the scenario, or part of it, rests on session-side behavior that phase 1 does not build: reconciliation before decisions at Start and Resume, orientation's "Awaiting promotion" and warnings, and the optional link check.

`tests/promotion-path-validation.md` records the verification commands run for this release and lists the live checks that remain.

## Scenarios

1. Simple repository whose merge Linear closes, the Action finds nothing to change: `unit: test_simple_merge_linear_closed_changes_nothing`.
2. Simple repository whose merge Linear misses (repository not covered, or a no-action rule on the entry branch), the push run sets Done and records the cause, and a PR that only says `Part of <ID>` is not evidence: `unit: test_missed_merge_sets_done_with_cause`, `unit: test_a_contributing_pr_is_not_evidence`; whether Linear really attaches nothing for an uncovered repository is `live`.
3. `staging`, `main`, release: the feature PR moves the issue to In Staging, the promotion's push run to In Main, a matching tag's run to Done: `unit: test_three_steps_advance_on_each_event`, `unit: test_merge_commit_promotion_reaches_main`; the real push and tag events are `live`.
4. Squash-merged promotions over two hops and then a tag, the carrier chain reaches each step: `unit: test_squash_promotions_over_two_hops`, `unit: test_rebase_promotion`, `unit: test_release_record_raises_last_branch_reach`.
5. Hotfix PR into `main`, the issue enters at In Main and counts as having reached `staging`: `unit: test_hotfix_into_main_enters_later`.
6. Two linked PRs, one still open, not advanced and the open PR reported with its age: `unit: test_open_second_pr_blocks_and_reports_age`, `unit: test_open_pr_blocks_and_reports_age`.
7. A person moved the issue back after its merge, the hold is preserved and reported, the Action's own earlier repair is not a hold: `unit: test_person_moved_back_is_held_own_repair_is_not`, `unit: test_hold_by_direction`, `unit: test_hold_is_preserved_and_reported`; whether `IssueHistory` `createdAt`, `fromState`, `toState` give each status change is `live`.
8. A follow-up PR with `Fixes <ID>` on an issue at In Staging, for both possible Linear behaviors: if Linear moves the issue back it is held and returns once the PR merges, if not it is reported as `path ahead of evidence` and never moved back: `unit: test_hold_is_preserved_and_reported`, `unit: test_path_status_with_an_open_follow_up_pr_is_ahead_of_evidence`; which behavior Linear shows, under each driver, is `live`.
9. A stacked PR merged into a feature branch that later squash-merges into `staging`, the issue reaches In Staging: `unit: test_stacked_pr_then_squash_into_staging`.
10. Status ahead of evidence, reported and not moved: `unit: test_status_ahead_of_evidence_is_reported`.
11. Release-scope feature whose implementation sub-issues reach In Staging, Ready for Dev recorded with PR references and the mapped status set; without a block it reports and writes nothing; later stages untouched: `unit: test_ready_for_dev_records_line_then_status`, `unit: test_no_block_reports`, `unit: test_unmapped_stage_reports`, `unit: test_stage_already_set_reports`, `unit: test_all_dependencies_merged_or_canceled_ticks`; that the write appears in Linear as the app, and that Linear keeps the `- [x] Ready for Dev:` line verbatim, are `live`.
12. Closing word in a squash commit message on a multi-row path, validation reports the exposure: `unit: test_rows_exist` (the "Commit-message linking / team and repository" row exists; a static check); the check against a real repository and team is `live`.
13. Promotion PR that a person gave `Fixes` lines, the plugin moves nothing backward, a backward move by Linear holds the issue until the promotion merges, and the issue then advances: `unit: test_finish_repair_never_fights_the_action`, `unit: test_hold_is_preserved_and_reported`, `unit: test_a_move_not_below_the_evidence_is_no_hold`; Linear's actual move is `live`.
14. Migration of an existing contract, the Action proposed, no section means no contract edit, a branch rule yields a path proposal with the Action and sentence set, a spine gate on `main` with a `staging` entry gets a manifest item, and the gate files are compared: `unit: test_action_item_defaults_to_yes_and_carries_role_and_secret_lines`, `unit: test_path_proposal_comes_with_sentence_set_and_action`, `unit: test_spine_gate_uses_the_proposed_entry_branch`, `unit: test_file_comparison_renders_safely_and_proposes_replacements`; running the migration skill is `live`.
15. A blocker at In Staging clears the work it blocks, a blocker in another repository at an "Also merged on this team" status clears it, one at an unrecognized status is reported and stays open: `unit: test_linear_merge_state`, `unit: test_also_merged_statuses_are_outside_the_order_whatever_their_type`, `unit: test_start_row_reads_blockers_as_merged_or_canceled`, `unit: test_resume_row_rechecks_blockers_as_merged`; the session-side reconciliation at Start and Resume, including reporting the unrecognized status, is `phase 2`.
16. Retirement triggers at merged in a multi-row path, a to-spec parent whose sub-issues were all canceled is reported and not moved: `unit: test_retirement_trigger`, `unit: test_fundamentals_keys_and_exception`, `unit: test_all_canceled_parent_reported`.
17. `main` default with `staging` entry, the spec lands on `staging`, a spine amendment targets `staging` and the gate is verified there, a promotion carrying the amendment merges into `main` without the gate blocking it, and links use `staging` paths or permalinks: `unit: test_entry_branch_in_landing_and_links`, `unit: test_source_of_truth_links_use_entry_branch`, `unit: test_setup_spine`, `unit: test_amend_spine`, `unit: test_spine_section_template`, `unit: test_promotion_into_non_entry_base_skips`, `unit: test_finish_links_use_entry_branch_and_qualify_older_contracts`; the end-to-end flow is `live`.
18. Two repositories on one team, A on `staging`, `main`, release and B on `main` to Done, both `Status driver: action`: a hotfix into A's `main` lands at In Main, a PR into B's `main` lands at Done, validation FAILs a third repository still on `linear`: `unit: test_hotfix_into_main_enters_later`, `unit: test_missed_merge_sets_done_with_cause`, `unit: test_default_merge_rule_fails_other_than_no_action`, `unit: test_rows_exist`; the team and both repositories are `live`.
19. An issue with closing-linked PRs in both repositories of scenario 18: B's part recorded and nothing set while A's PR is open, A sets its status when B is at its last step, only the first-sorting repository writes the last status, nothing advances with B's PR open, `no record from <B>` when B lacks the Action, `paths disagree` for a third repository: `unit: test_spanning_issue_writes_record_and_waits`, `unit: test_other_part_finished_sets_own_status`, `unit: test_open_pr_elsewhere_blocks`, `unit: test_open_pr_in_own_repository_blocks`, `unit: test_missing_record_reports`, `unit: test_all_finished_only_first_repository_writes`, `unit: test_paths_disagree_reports`; the PR attachment metadata field names (`PR_ATTACHMENT_FIELDS`), whether attachments carry a closing flag, attachment creation and same-URL replacement through `issues:create`, and repository-name case in attachment URLs are `live`.
20. Linear unavailable during a push run, the run fails visibly and the next run completes the advances, each applied once: `unit: test_linear_down_fails_then_next_run_completes_once`.
21. Three merges seconds apart, GitHub cancels the middle pending run and the last run's sweep advances all three issues, each once: `unit: test_concurrency_never_cancels` (the workflow never cancels a run in progress; the three-merge sweep itself is not exercised by a unit test), `unit: test_per_issue_failures_do_not_stop_the_run`; GitHub's pending-run cancellation is `live`.
22. A tag created by a release workflow with `GITHUB_TOKEN`, the `workflow_run` trigger runs the release step and without it the next scheduled run does: `unit: test_workflow_run_follows_the_named_workflow`, `unit: test_schedule_every_six_hours`; whether `workflow_run`, tag, and release events start runs and the display names match is `live`.
23. A revert PR of an evidence PR, carrying the original identifier in its head branch, not counted as evidence: `unit: test_revert_by_branch_alone_is_not_evidence`, `unit: test_skip_and_revert`, `unit: test_non_reverts`.
24. Manual dry run, lists the advances it would make and writes nothing: `unit: test_dry_run_writes_nothing`, `unit: test_dry_run_says_so_before_the_summary_and_in_the_file`, `unit: test_dispatch_inputs`.
25. Action not installed, validation WARNs on a one-row path and FAILs on a multi-row path, orientation reports it, a session's finish read-back still repairs its own merged issue: `unit: test_status_action_row_compares_rendered_workflow` (static), `unit: test_finish_repair_line_and_integration_off_route`; orientation's report is `phase 2`; validation against a live repository is `live`.
26. Each run requests a client-credentials token with the fixed scopes, writes appear as the app, a 401 mid-run leads to one new token request, and a configured team not granted to the app fails the run before any write naming the grant: `unit: test_token_uses_client_credentials_and_fixed_scopes`, `unit: test_401_requests_one_new_token`, `unit: test_second_401_raises_auth_error`, `unit: test_can_read_team`, `unit: test_team_unreadable_fails_before_any_write`, `unit: test_revoke_attempted_after_run`; the token and `/oauth/revoke` request shapes (and whether revoke works for client-credentials tokens), the not-found and forbidden shapes from `team(id:)` and `issue(id:)`, whether `team(id:)` accepts the stored id, the GraphQL variable types and query complexity, and the writes appearing as the app are `live`.
27. Link check enabled, a PR into the entry branch with no linked issue fails the check, disabled by default: `phase 2`.
28. A team with a Linear Releases automation that sets In Main and a loop with a pull-request trigger, validation names the path status for manual verification and the loops row lists the loop and its trigger: `unit: test_release_automations_row_names_path_status`, `unit: test_loops_row_is_informational_and_never_fails`; the Loops query fields (`enabled`, `triggerType`, `team`) are guessed and need a `live` workspace.
29. A revert PR whose description carries `Fixes <ID>`, the Action counts no evidence from it and a backward move it causes is a hold: `unit: test_skip_and_revert`, `unit: test_hold_is_preserved_and_reported`; what Linear does with the description is `live`.
30. A to-spec parent with three sub-issues, two merged into `staging` and the third open, a sibling's PR carrying `Fixes <parent-ID>` merges, the parent does not move and is reported as `parent ahead of sub-issues`, and moves once the third merges: `unit: test_parent_waits_for_unmerged_sibling`. A to-spec parent whose `Spec:` permalink names another repository is not capped or moved here: `unit: test_foreign_to_spec_parent_is_not_moved`. Any other implementation-scope parent is never moved before a person sets its entry status, and follows its sub-issues the same way after: `unit: test_other_parent_before_the_entry_step_waits_for_a_person`, `unit: test_approved_parent_follows_its_sub_issues`, `unit: test_approved_parent_waits_for_its_slowest_sub_issue`. Whether Linear returns the `Spec:` line as a bare URL or a markdown link (`is_to_spec_parent` matches the bare form) is `live`.
31. After a merge Linear missed, a person moves the issue from Todo to In Progress, not a hold, and the next run sets the evidenced status: `unit: test_hold_by_direction`, `unit: test_a_move_not_below_the_evidence_is_no_hold`, `unit: test_forward_to_the_evidenced_step`.
32. An evidence PR merged into an integration branch that is then abandoned, reported as `path evidence off-path` with its age, the issue does not advance: `unit: test_off_path_and_open_prs_are_both_reported_off_path_first`, `unit: test_unreached_is_off_path`, `unit: test_path_status_with_off_path_evidence_is_ahead_of_evidence`.
33. A repository the integration does not cover, with an issue at In Staging for 45 days, the PR listing reaches back to when the issue entered a path status and the run succeeds, and another repository's issue at a shared path status with no PR here is left alone: `unit: test_old_issue_extends_lookback`, `unit: test_attachment_pr_outside_lookback_counts`, `unit: test_path_status_with_no_prs_here_is_left_alone`.
34. A multi-row path whose team default merge rule lands in a legacy Merged `started` state, validation FAILs: `unit: test_default_merge_rule_fails_other_than_no_action` (static); the team read is `live`.
35. A promotion into `main` carrying a spine amendment while `validate-spine` is required on `main`, the current workflow passes it without validating, an older copy would fail it and validation FAILs that setup, and `setup-spine` then migration proposes no gate-file change: `unit: test_promotion_into_non_entry_base_skips`, `unit: test_entry_base_still_validated`, `unit: test_head_cannot_redefine_entry_branch`, `unit: test_workflow_passes_base_ref`, `unit: test_spine_gate_uses_the_proposed_entry_branch`; the required-check setup and the two skills run are `live`.
36. A `deploy workflow <name> to production` release record, a deployment by another workflow does not reach the release step and one from the named workflow whose `sha` contains the carrier does: `unit: test_deploy_needs_named_workflow`, `unit: test_deploy_sha_must_descend_from_carrier`, `unit: test_only_the_named_environment_counts`.
37. Integration off, the Action installed, a multi-row path, a session that sees its PR merge sets the entry status and never Done, and the Action carries the issue onward: `unit: test_finish_repair_line_and_integration_off_route`, `unit: test_finish_repair_never_fights_the_action`, `unit: test_three_steps_advance_on_each_event`; a session run is `live`.
38. An installed `status_action.py` older than the plugin's template, validation WARNs and migration proposes the replacement: `unit: test_status_action_row_compares_rendered_workflow`, `unit: test_file_comparison_renders_safely_and_proposes_replacements`, `unit: test_replacement_renders_with_the_plugin_script`; the comparison against an installed copy is `live`.
39. Release record `tags matching v* except *-*`, `v1.3.0-rc.1` does not reach the release step and `v1.3.0` does: `unit: test_tag_glob_and_except`, `unit: test_an_excluded_tag_does_not_count_but_another_containing_tag_does`, `unit: test_release_record_raises_last_branch_reach`.

## Action reports

Failures (the run exits non-zero):

- `path evidence unavailable: <ID> (git history unavailable|GitHub unavailable)`
- `path history unreadable: <ID>`
- `Linear unavailable: <ID>`
- `Linear team not readable: <KEY> (...)`
- `run stopped: <class>`
- `Ready for Dev not recorded: <ID> (the team has no status <name>)`

Informational reports:

- `path held: <ID> (moved back to <status>)`
- `path ahead of evidence: <ID>`
- `path not advanced: <ID> (at <status>)`
- `path open PR: <ID> (PR #<number>, open <days> days)`
- `path evidence off-path: <ID> (PR #<number> into <branch>, merged <days> days ago)`
- `spans repositories: paths disagree: <ID>`
- `spans repositories: <ID> (no record from <repository>)`
- `parent ahead of sub-issues: <ID>`
- `parent sub-issues all canceled: <ID>`
- `Ready for Dev not recorded: <ID> (<reason>)`, where `<reason>` is `no release evidence block`, `Ready for Dev unmapped`, `stage already set`, `<dependency ID> at <status>`, or `description changed during write`
- `status changed during write: <ID> (now <status>)`

## Live checks that remain

These rest on a live Linear workspace, a live GitHub repository with the Action installed, or Codex, and no unit test settles them. They are also the spec's "Open before building" items, which decide the token budget and the write scope.

- Linear's PR attachment fields (`PR_ATTACHMENT_FIELDS`), and whether attachments carry a closing or contributing flag; the spanning hold cutoff counts every linked PR's merge until one is confirmed.
- Whether Linear returns the to-spec `Spec:` line as a bare URL or a markdown link.
- The client-credentials token and `/oauth/revoke` request shapes, and whether revoke works for client-credentials tokens.
- The not-found and forbidden error shapes from `team(id:)` and `issue(id:)`; whether `team(id:)` accepts the id setup stores.
- The GraphQL variable types in the client's queries and the query complexity of the issue listings.
- Whether `issues:create` covers creating and updating an attachment by URL, and whether the same URL replaces it.
- Whether `IssueHistory` `createdAt`, `fromState`, `toState` give each status change, and whether GitHub-driven changes carry `botActor.type = 'github'`.
- Whether Linear keeps `- [x] Ready for Dev:` verbatim in a description.
- Whether repository names in PR attachment URLs match `GITHUB_REPOSITORY`'s case (compared exactly).
- That `merge_group.base_ref` arrives as `refs/heads/<name>` and `repository.default_branch` is present in the `merge_group` payload.
- The Loops query fields (`enabled`, `triggerType`, `team`).
- Live GitHub trigger behavior: `workflow_run`, tag, and release events start runs, and workflow display names match.
