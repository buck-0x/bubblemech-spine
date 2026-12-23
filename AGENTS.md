# Working on bubblemech-spine

This repository ships Markdown skills, templates, and references for tracking agent work in Linear from Codex and Claude Code. Changes to these instructions are changes to the product's behavior.

## Read for the change

- Before changing tracking behavior, read `references/fundamentals.md`, then the affected skill and the templates or references it consumes. Keep the invariants and their implementation consistent.
- When changing setup or migration, trace both newly configured repositories and existing repositories through the affected flow. Template changes alone do not update installed tracker contracts.
- Use `README.md` for the shipped interface, `docs/guide.md` for how it works and the steps people take by hand, and `tests/README.md` for acceptance scenarios. Contributor-facing process lives in `CONTRIBUTING.md`. Read relevant files in `docs/specs/` and `docs/plans/` for design rationale; they include historical instructions. Preserve that history rather than rewriting old designs to describe current behavior.

## Keep the packages aligned

- Maintain the same skill set in both agents. Codex discovers `skills/` through `.codex-plugin/plugin.json`; Claude Code lists each skill explicitly in `.claude-plugin/plugin.json`.
- When adding or renaming a skill, update its registration and the README and guide examples. Check its Codex invocation policy in `agents/openai.yaml` when present; preserve explicit-only setup and migration behavior.
- For releases, keep versions consistent across both plugin manifests and the version fields in `.claude-plugin/marketplace.json`. Check `.agents/plugins/marketplace.json` when changing Codex marketplace packaging.
- Keep shared procedures usable from both agents. Follow the existing README convention for Codex and Claude Code invocation examples.

## Verify the affected behavior

- Run `python3 -m unittest discover -s tests` and `git diff --check`; check referenced paths and parse any changed JSON manifests. Verify template placeholders and insertion markers still match the skills that render them.
- For behavior changes, use the relevant acceptance scenarios in `tests/README.md` in a scratch repository. For packaging changes, use its packaging checks. Report which checks actually ran and which need a live Linear workspace or another agent environment; static review alone does not establish behavioral correctness.
- After editing a template, run `python3 scripts/contract_upgrade.py record-wordings` and commit `scripts/known-wordings.txt`; the test suite fails when a current block is missing from the list.
- After editing `references/graphql.md`, run `python3 scripts/contract_upgrade.py record-graphql` and commit `scripts/known-graphql.txt`; the test suite fails when the current file is missing from the list.

## This repository's own tracking

This repository tracks its own work in GitHub Issues on `buck-0x/bubblemech-spine`, not in Linear or any other tracker the plugin supports. Do not create or update Linear issues for work on this repository, and do not run this plugin's skills against it; acceptance scenarios run in scratch repositories.

- Before tracked work, read the issue (`gh issue view <number>`). If the work has no issue, ask whether to open one; don't invent one.
- Include the issue number in the branch name, and close the issue from the PR with `Fixes #<number>`.
- Keep status, decisions, approvals, and completion evidence in the issue and its PR.
- The shipped templates configure consuming repositories; their example teams, projects, and identifiers are not this repository's configuration. If `docs/agents/issue-tracker.md` is added here, it names GitHub Issues. If a project spine is added, follow its orientation and amendment rules.
