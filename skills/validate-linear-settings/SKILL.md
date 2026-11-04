---
name: validate-linear-settings
description: "Use when the user asks to validate a repository's Linear settings, audit configuration drift, or check auto-close, Git attachment format, branch naming, release stage mappings, or PR status automations."
disable-model-invocation: true
---

# Validate Linear Settings

Audit the repository's tracker contract and relevant Linear settings. Run only when the user requests validation. This is a read-only exception to trusting saved configuration, not a lifecycle boundary or permission to repair settings.

**Announce at start:** "Using the validate-linear-settings skill to audit this repository's Linear settings."

## Process

1. **Establish expected values.** Read `docs/agents/issue-tracker.md`, applicable repository instructions, and any policy files they explicitly reference. Read this plugin's `references/fundamentals.md` and `references/settings-validation.md` (two directories up). The latter owns the check matrix, defaults, queries, and result rules. Identify the team ID/key, project ID/name, label/state overrides, GitHub integration value, release tracking value with its scope label and stage mappings, branch structure, and explicit settings overrides. Cite the source for each expectation. Conflicting policy is unverified; the observed setting never supplies its own expected value.

2. **Bound the audit.** A missing contract or one naming another tracker is `N/A — Linear tracking not configured`; suggest setup without running it. In a Linear contract, missing, `none`, or unexpanded required values fail local validation. Continue independent checks only where IDs identify the scope unambiguously; do not pick a team/project by similarity. Determine the repository and relevant PR target branches from local git metadata and repository policy. Unknown remote/target scope remains unverified; a settings audit needs no fetch, checkout, or issue creation.

3. **Establish GraphQL access.** Use an available tool capable of executing the reference's read-only GraphQL queries. Otherwise use an existing `LINEAR_API_KEY` through the reference's request procedure, even if narrower Linear MCP tools are present. Honor explicit repository restrictions on direct API access. Missing/disallowed access leaves live checks unverified; finish the local report. Never extract connector credentials or request secrets in chat. Read the plugin reference directly, so an older installed `docs/agents/linear-graphql.md` needs no rewrite.

4. **Collect evidence.** Identify the authenticated viewer/workspace and inspect the live schema before optional settings reads. Query the reference's independent groups, paginate every connection used to establish absence or uniqueness, and inspect HTTP and GraphQL errors. Complete all applicable matrix rows, including three separate auto-close rows, the release rows when release tracking is on (scope label, stage state categories, Git automation into stages, manual release-automation check), the promotion path rows (contract section, path and role states, status driver, path automation, default merge rule, commit-message linking, path branches, spine gate, shared team), the Status Action row, the informational Loops row, account-scoped Git attachment format, and both configured/generated branch structure. Apply target-branch overrides when checking PR automations and each path branch. For the Status Action row, run the plugin's `templates/status_action.py --render-workflow` (it needs no network and writes nothing) and compare its output with the installed `.github/workflows/status-action.yml`, and compare the installed `.github/scripts/status_action.py` with the plugin's script; a difference is a WARN that names the file. An unreadable loop list is `UNVERIFIED`, never a failure. Missing fields, permissions, pages, or samples leave affected checks unverified; retain independently verified results.

5. **Report.** Use the reference's findings format and overall-result precedence. Name the repository, viewer/workspace, team/project, target branches, and observation time. Include each check's expected value and policy source, actual value and evidence, verdict, and concrete next step. Every next step names the exact change for a human; the audit applies none of them. Separate API evidence from manual evidence. No API field for Git attachment display means `UNVERIFIED — manual verification required`, with the precise account-settings location.

## Read-only boundary

Run queries and local reads only. The audit makes no Linear mutations, repository edits, commits, lifecycle transitions, or probe issues. It does not invoke setup/migration, provision missing labels, rewrite a contract, change account preferences, or leave a cached "validated" flag. Report fixes for a later, separately requested action. Temporary request/response files may be used outside the repository; keep credentials out of them and out of logs.
