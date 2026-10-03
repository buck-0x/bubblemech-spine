# Framework-neutral tracking lifecycle

Date: 2026-10-01
Status: Implemented; live acceptance pending

## Purpose

Implementation sessions need an explicit entry point for the tracking conventions already defined by this plugin. The user approved adding a small neutral skill, an AGENTS.md pointer independent of spine setup, and lifecycle validation. Hooks and a separate tracking service remain outside this change.

## Design

1. `skills/linear-tracking/SKILL.md` handles start, wait for input, resume, and finish for any framework. It reads fundamentals and the installed tracker contract. Repository settings, wayfinder exceptions, retirement, and spine procedures stay in their existing sources.
2. The skill description allows discovery; `templates/tracking-block.agents.md` explicitly routes sessions to the skill. Neither is guaranteed runtime activation. Missing or non-Linear configuration makes the skill inapplicable; invalid Linear configuration allows safe local work but no Linear writes or retirement.
3. Basic setup offers the tracking block whether or not a spine is wanted. Migration inventories it as its own approved change, including for otherwise-conformant contracts. A shared installation reference defines create, append, replace, no-op, malformed-marker, decline, and concurrent-edit behavior. Preserve unrelated instructions and spine excerpts.
4. Each boundary rereads current issue state. Human cancellation, reassignment, and review state are preserved. Dependencies and ownership are checked before starting or resuming. Needs Human applies to the active open issue when input is required.
5. Completion is one summary, reused or corrected rather than duplicated. Unknown write outcomes require read-back before retrying. Paginated comment and dependency queries support this on the GraphQL fallback. Uncertain or unavailable tracking stays visible in local pending records and actionable `SYNC-TODO` output.
6. GitHub-driven work uses PR status integration. Wayfinder decision tickets retain manual resolution and their answer as the completion comment. Existing archival and spine procedures remain authoritative.
7. Both packages expose six skills, versioned together at 0.6.0. Setup and migration retain explicit invocation policies; lifecycle permits implicit invocation. Historical designs remain unchanged.

## Acceptance

Use `tests/lifecycle-scenarios.md`. Compare the prior instructions against the new skill in isolated agent scenarios; exercise pointer edits in scratch files and check package consistency. Run live installation and lifecycle cases in Codex and Claude Code separately before claiming cross-agent runtime coverage. Simulations cannot prove runtime discovery, authentication, mutation success, or API behavior.
