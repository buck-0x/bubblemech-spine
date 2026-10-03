# Tracking lifecycle implementation plan

**Goal:** Make the approved neutral lifecycle available to fresh and existing configured repositories without requiring a spine.

**Architecture:** Markdown skill plus a managed AGENTS.md pointer; existing tracker contracts retain settings and workflow-specific procedures. No runtime service or hook.

**Constraints:** Preserve both package interfaces, historical specs, existing repository instructions, migration approval boundaries, and wayfinder exceptions. No live Linear writes during repository development tests.

## Tasks

- [x] Baseline: evaluate the existing instructions for resumed cancellation, duplicate completion, uncertain writes, activation without a spine, and migration of AGENTS.md containing a spine block. Record unsupported inferred safeguards.
- [x] Add the neutral skill and its implicit Codex policy. Add the managed pointer template and shared installation reference. Cover context, four lifecycle boundaries, duplicate-safe completion, recovery, and framework vocabulary.
- [x] Wire setup and migration to the pointer reference. Add separate migration proposals for stale lifecycle and escalation text; preserve existing insertion anchors and custom sections.
- [x] Add paginated GraphQL context, blocker, and comment reads plus a completion-comment correction recipe. Verify field shapes against Linear's published schema.
- [x] Register the sixth skill, align release versions at 0.6.0, and replace current unbuilt-core documentation with activation and troubleshooting guidance.
- [x] Run isolated lifecycle scenarios and actual scratch-file pointer edits; address discovered contradictions. Record evidence and remaining live checks in `tests/lifecycle-validation.md`.
- [x] Verify manifest JSON, registered skill paths, invocation policies, template placeholders/markers, Markdown references, and `git diff --check`; review the final diff.

## Validation limits

Full installation and live Linear acceptance in both applications require separate scratch-project runs. Record those as pending rather than equating instruction simulations with runtime tests.
