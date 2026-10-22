# Completion scopes implementation plan

**Goal:** Let a tracked repository distinguish implementation completion from accepted release, opt-in, without breaking PR-driven completion or changing team automation.

**Spec:** `docs/specs/2026-10-22-completion-scopes-design.md`

**Architecture:** One team label for scope, a contract section mapping suggested stage names to team statuses, an evidence block on release-scope issues, a manual closure route, and scope-aware retirement and orientation. No new skill; setup, migration, and validation gain opt-in steps. Package registration and the unreleased 0.6.0 version stay unchanged.

## Tasks

- [x] Verify Linear platform capabilities from current docs (team/target-branch automation only, non-closing word behavior, parent auto-close from Git events, Releases). Record them in the design.
- [x] Add the completion-scope invariant to `references/fundamentals.md` (scope, stage categories, magic-word rule, manual release route, no inferred deployment/acceptance/authority).
- [x] Add `## Completion scope and release stages` to `templates/issue-tracker.linear.md` with `Release tracking: off` default, the stage table with `{{...}}`-free wording, the evidence block shape, PR linkage rules, and required team settings. Make the status-flow bullet and retirement step scope-aware.
- [x] Extend `skills/linear-tracking/SKILL.md`: scope detection at context, a release-stage boundary, completion summary fields for release-scope issues, scope-aware retirement handoff.
- [x] Extend `skills/orient-spine/SKILL.md`: read the section, add the Release obligations table and warnings.
- [x] Extend `skills/setup-linear-tracking/SKILL.md` (opt-in step with status discovery, read-only automation inspection, settings report), `references/migrate-retrofit.md` and `skills/migrate-linear-tracking/SKILL.md` (separate idempotent manifest item), `skills/validate-linear-settings/SKILL.md` and `references/settings-validation.md` (new rows and severity changes).
- [x] Add `docs/examples/issue-tracker.simple.md`, `docs/examples/issue-tracker.powertrain.md`, and `docs/examples/powertrain-release-migration.md` (exact settings changes, decisions required).
- [x] Add `tests/completion-scope-scenarios.md`, `tests/test_completion_scope_contract.py` (static consistency), and `tests/completion-scope-validation.md`. Update README (table, acceptance scenario, out-of-scope note) and `tests/lifecycle-scenarios.md`.
- [x] Run `git diff --check`, JSON manifest parsing, placeholder/marker checks, `python3 -m unittest discover -s tests`, `claude plugin validate`; record results; review the diff; commit and open the PR.
