# Install the tracking pointer

Read from setup or migration before proposing or editing the repository's `AGENTS.md`. Source: `templates/tracking-block.agents.md` at the plugin root. The block is independent of the optional project spine.

1. Read `AGENTS.md` if it exists. If absent, propose creating it with the block. If it has no tracking markers, propose appending a blank line and the block. Preserve all existing text, including any `spine:begin` / `spine:end` block.
2. If exactly one ordered pair of `<!-- linear-tracking:begin -->` and `<!-- linear-tracking:end -->` exists, compare the enclosed block with the template. Identical means no change. Otherwise propose replacing only that inclusive marker range. Unmatched, reversed, or repeated markers require resolving the ambiguity with the user before editing; leave the file intact meanwhile.
3. Show the exact proposed change. Setup includes it with the config-file review; migration includes it as its own manifest item before the confirm gate. Flag any existing instruction that conflicts with the proposed pointer for the user to resolve; do not silently remove it. If the user declines, preserve the file and report `SYNC-TODO: install the Linear tracking pointer in AGENTS.md`; tracking remains available by explicit skill invocation.
4. Before writing, re-read the file. If it changed since the proposal, recompute and show the new diff rather than applying a stale replacement. Preserve unrelated uncommitted edits; stage only the approved change. On a normal clean run, include `AGENTS.md` by exact path in the setup or migration commit only when changed. A repeated run with the current block writes nothing.

The pointer asks agents to use the skill; it is not a runtime hook or a guarantee of automatic invocation. Existing repositories obtain it by re-running migration, even when their tracker contract otherwise needs no change.

In Claude Code, verify AGENTS.md is loaded (`/memory`) in a session that started in that repository; an existing CLAUDE.md or instruction-file setting can suppress it. If it is absent from context, report the AGENTS.md prerequisite in `docs/guide.md` ("Prerequisites") and use explicit lifecycle invocation until loading is configured. Installing the block alone is not evidence that the app loaded it.

A session that started in another repository, such as a home repository that reaches this one, is not expected to have this block in context. Routing there rests on the lifecycle skill's description and on the optional `templates/home-block.agents.md`, which your human partner copies into the home repository's `AGENTS.md`; setup and migration do not install it.
