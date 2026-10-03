# Working on linear-tracking

This repository ships Markdown skills, templates, and references for tracking agent work in Linear from Codex and Claude Code. Changes to these instructions are changes to the product's behavior.

## Read for the change

- Before changing tracking behavior, read `references/fundamentals.md`, then the affected skill and the templates or references it consumes. Keep the invariants and their implementation consistent.
- When changing setup or migration, trace both newly configured repositories and existing repositories through the affected flow. Template changes alone do not update installed tracker contracts.
- Use `README.md` for the shipped interface and acceptance scenarios. Read relevant files in `docs/specs/` and `docs/plans/` for design rationale; they include historical instructions. Preserve that history rather than rewriting old designs to describe current behavior.

## Keep the packages aligned

- Maintain the same skill set in both agents. Codex discovers `skills/` through `.codex-plugin/plugin.json`; Claude Code lists each skill explicitly in `.claude-plugin/plugin.json`.
- When adding or renaming a skill, update its registration, README examples, and skill counts. Check its Codex invocation policy in `agents/openai.yaml` when present; preserve explicit-only setup and migration behavior.
- For releases, keep versions consistent across both plugin manifests and the version fields in `.claude-plugin/marketplace.json`. Check `.agents/plugins/marketplace.json` when changing Codex marketplace packaging.
- Keep shared procedures usable from both agents. Follow the existing README convention for Codex and Claude Code invocation examples.

## Verify the affected behavior

- Run `git diff --check`; check referenced paths and parse any changed JSON manifests. Verify template placeholders and insertion markers still match the skills that render them.
- For behavior changes, use the relevant acceptance scenarios in `README.md` in a scratch repository. For packaging changes, use its installation checks. Report which checks actually ran and which need a live Linear workspace or another agent environment; static review alone does not establish behavioral correctness.

## This repository's own tracking

The shipped templates configure consuming repositories. Their example identifiers and setup instructions are not this repository's Linear configuration. If `docs/agents/issue-tracker.md` is added here, read it before tracked work; if a project spine is added, follow its orientation and amendment rules. Until then, use the user's supplied issue context rather than inventing a team, project, or spine.
