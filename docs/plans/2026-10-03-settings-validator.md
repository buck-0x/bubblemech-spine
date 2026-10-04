# Linear settings validator implementation plan

> Execute in the current isolated worktree. Use writing-skills scenarios to test the instructions and verification-before-completion before reporting results.

**Goal:** Ship the approved read-only GraphQL settings audit for Codex and Claude Code.

**Architecture:** A short skill orchestrates local-policy discovery, GraphQL reads, and a findings table. One plugin reference owns query recipes and evaluation rules. Existing setup/migration and copied repository recipes remain unchanged.

**Tech stack:** Markdown skills, YAML invocation policy, JSON plugin manifests; scratch fixtures and GraphQL schema validation for verification.

## Constraints

- Read-only, explicitly requested invocation; no repair mode or runtime hook.
- Audit all three auto-close settings, account-scoped Git attachment format, and branch structure alongside contract and PR automation checks.
- Honor explicit repository policy and access restrictions; missing evidence is unverified.
- Keep historical designs and installed contracts intact; maintain both agents' registrations.

## Tasks

- [x] Baseline: simulate drift, partial GraphQL errors/pagination, branch overrides, and restricted access using the current shipped guidance. Record instruction gaps before writing the skill.
- [x] Create `skills/validate-linear-settings/SKILL.md` and `agents/openai.yaml`: explicit invocation, expected-value discovery, scoped read-only GraphQL access, complete findings, and no automatic repair.
- [x] Create `references/settings-validation.md`: canonical defaults and override rules; introspection, identity, scoped contract reads, auto-close, Git automation, branch format/sample, and unsupported attachment-preference handling. Query each connection with its own cursor and evaluate effective target-branch rules.
- [x] Update `references/fundamentals.md`, `.claude-plugin/plugin.json`, `.codex-plugin/plugin.json`, and README: expose the new audit, explain its exception, list seven skills and both invocation examples. Preserve all versions and setup/migration policies.
- [x] Add `tests/settings-validation-scenarios.md`; run the skill against scratch repositories with fixture responses, checking complete findings and unchanged file hashes. Review query syntax against the downloaded schema and run packaging/placeholder/path/whitespace checks plus native Claude plugin validation.
- [x] Record actual evidence and pending live checks in `tests/settings-validation-results.md`; review the final diff and fix findings before completion.
