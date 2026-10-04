# Linear settings validator

**Date:** 2026-10-03
**Status:** Approved for implementation in conversation

## Purpose

Add `validate-linear-settings`, an explicitly requested, read-only audit of a repository's tracker contract against live Linear settings. Ordinary work sessions continue to trust the contract. The audit uses GraphQL queries to expose drift without provisioning, migrating, or changing anything.

## Scope and expected values

The audit covers the configured team and required project, label and workflow-state mappings, PR status automation, all three auto-close settings, Git attachment display format, and branch naming structure.

- Inactivity auto-close, parent auto-close, and child auto-close are disabled by default. Explicit repository policy can override each independently. Auto-archive is reported as context, not confused with auto-close.
- Git attachment display defaults to `Title+Repository`. This is an account preference for the authenticated viewer, not a team setting.
- Branch names retain the complete issue identifier and satisfy any explicit repository structure or prefix. No personal prefix is imposed on all consuming repositories. Check both the workspace template and a generated `Issue.branchName` for an existing issue in the configured project. Null template means Linear's default, not a broken setting.
- Use the contract's existing label/state overrides. Needs Human must be a Started state. The default PR review and completion expectations follow the contract's GitHub integration value and any documented workflow exceptions.

Repository policy supplies expected values; observed settings are evidence, not implicit policy. Conflicting or ambiguous policy produces an unverified finding. The plugin's baseline is an audit recommendation, not a new permission to change a team's workflow.

## Access and evidence

The explicit audit is a bounded exception to the normal trust-the-config and MCP-first rules. Prefer an available tool that can execute read-only GraphQL; otherwise use an existing `LINEAR_API_KEY` against `https://api.linear.app/graphql`. Respect explicit repository access restrictions. Missing credentials leave live checks unverified while local checks still run. Never extract credentials from a connector or ask for secrets in chat.

Read the plugin's audit reference directly; existing repositories do not need their copied GraphQL recipes refreshed. Use introspection to check field availability, then query independent groups separately. Inspect HTTP status and GraphQL errors, paginate every connection needed to establish absence or uniqueness, and distinguish missing data from confirmed drift. No probe issues or writes are needed.

The published schema exposes team auto-close settings, `Organization.gitBranchFormat`, `Issue.branchName`, and branch-specific Git automation rules. It does not currently expose a documented field for Git attachment display. Inspect the live schema for a supported read; when none exists, report `UNVERIFIED — manual verification required` and point to Account settings > Code & reviews > Git attachment format. Do not infer the preference from an attachment's title, mutate a flag to read it, or claim it is verified.

Git automation checks resolve the effective rule for each relevant PR target branch. A branch-specific rule with a null state disables the event rather than inheriting the default. Repository integration coverage is a separate check: team rules or a workspace GitHub integration alone do not establish that this repository is connected. Unknown coverage or ambiguous regex precedence remains unverified.

## Output and boundaries

Return one table with check, scope, expected value and policy source, actual value and evidence, result, and suggested fix. Results are `PASS`, `FAIL`, `WARN`, `UNVERIFIED`, or `N/A`. A confirmed mismatch against explicit policy or a required tracking invariant fails; a mismatch against an overridable plugin recommendation warns. Overall result is FAIL if any check fails, otherwise INCOMPLETE if any required check is unverified, otherwise WARN if any warning remains, otherwise PASS.

Identify the repository, viewer, workspace, team, project, target branches, and observation time. Manual evidence is labeled separately from GraphQL evidence. A run writes no repository files or Linear records, starts no tracking lifecycle, and offers concrete next steps rather than running setup or migration.

## Packaging and rollout

Add the skill to Claude Code's explicit list and use Codex's existing `skills/` discovery. Disable implicit invocation in the new Codex policy and in Claude frontmatter. Update README skill count and both invocation examples. Add the explicit audit exception to fundamentals. No release is requested, so existing manifest versions remain aligned and unchanged.

Keep setup, migration, and installed tracker contracts unchanged. Both fresh and previously configured repositories can invoke the new skill using the same contract. Automatic invocation from setup or migration, repairs, a standalone validator program, CI enforcement, and unrelated workspace settings are out of scope.

## Validation

Use scratch repositories and simulated GraphQL responses to exercise drift, policy overrides, incomplete pagination, partial errors, branch-specific disabled events, account-preference gaps, missing/restricted access, malformed contracts, and repeat-run read-only behavior. Validate query documents against Linear's public schema, JSON/YAML packaging and skill registration, referenced paths, template placeholders, and whitespace. Record simulation versus live execution explicitly; real workspace permissions and independent Codex/Claude invocation remain live acceptance checks.

## Sources

- [Linear GraphQL API](https://linear.app/developers/graphql), including authentication, introspection, partial errors, and archived resources.
- [Public GraphQL schema](https://raw.githubusercontent.com/linear/linear/master/packages/sdk/src/schema.graphql), inspected on 2026-10-03.
- [Code & reviews account settings](https://linear.app/docs/code-and-reviews).
- [Issue status automations](https://linear.app/docs/configuring-workflows) and [parent/sub-issue automations](https://linear.app/docs/parent-and-sub-issues).
