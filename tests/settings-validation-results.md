# Settings validator validation — 2026-10-03

Scope: the new `validate-linear-settings` skill, its query/evaluation reference, and package/documentation wiring. No live Linear calls, settings changes, or plugin installation changes were made.

## Baseline

Before the new skill existed, a read-only agent evaluated three supplied scenarios against the existing setup, migration, contract, fundamentals, and GraphQL instructions. It found no audit matrix or query procedures for auto-close, attachment display, branch-template structure, or effective target-branch automation. It also identified that work-time permission to use `branchName` verbatim did not establish that the generated name preserved the issue identifier.

The baseline agent already handled partial errors, pagination, and access restrictions conservatively. These are observed instruction gaps and missing audit behavior, not evidence that an agent performed unsafe live writes.

## Scratch repositories and instruction simulations

Two isolated agents applied the new skill to the fourteen semantic cases in `tests/settings-validation-scenarios.md`, including explicit-policy severity variants. They read actual scratch contracts and local Git metadata; GraphQL responses were supplied as scenario facts, not executed requests.

The simulations distinguished three independent auto-close results, accepted per-setting overrides, separated default warnings from explicit-policy failures, retained unknowns after partial errors, requested remaining label pages, selected a null target-specific merge rule over the default Done rule, and left conflicting regex precedence unresolved. Missing preference/schema/coverage evidence stayed unverified. Restricted or absent access did not trigger credential extraction, setup, migration, or any writes.

The first pass exposed fixture limitations rather than runtime instruction defects:

- A prefix-required case inherited a template without that prefix. The scenario now specifies `brad/{issueIdentifier}-{issueTitle}` for its isolated generated-name tests, and separately tests inconsistent template/sample evidence. A focused rerun separated identifier and prefix failures correctly and left unexplained configured-prefix semantics unverified.
- The original existing-install fixture changed only copied GraphQL recipes, leaving its contract identical to fresh setup. An additional fixture rendered the actual tracker template from `ef2a96e^`, which predates the lifecycle addition. Fresh and historical contracts produced equivalent simulated audit expectations and used the plugin reference; neither rewrote the old copied recipes. Two repeats with supplied current manual confirmations labeled those confirmations manual, not GraphQL evidence.

Seven scratch repositories covered fresh setup, stale copied recipes, historical contract, overrides, restricted access, invalid project, and manual integration. All file and Git-metadata hashes matched their before manifests after the runs and focused repeats. The simulations' tool traces contained local reads only: no live GraphQL, credential access, mutation, fetch, checkout, setup, or migration.

Actual local branch checks exercised six strings with Git syntax validation, case-insensitive exact-identifier boundaries, and an explicit `brad/` prefix. `brad/eng-123-title` and `brad/xeng-12-title` failed the ENG-12 requirement; lower/upper-case exact identifiers passed; a different prefix and invalid Git syntax failed their respective checks.

These fixtures omit serialized response bodies and some concrete identity/schema details. Findings are simulated decisions, not an end-to-end query-response or live API pass. Successful individual rows do not make an entire audit pass when the fixture lacks attachment or integration-coverage evidence.

## Query and packaging checks

- Parsed and validated all **11 GraphQL query documents** against the downloaded public Linear schema with `graphql-core`. All were query operations, with zero syntax/schema validation errors. This verifies operation shape, not live permissions or effective settings.
- Schema source: `https://raw.githubusercontent.com/linear/linear/master/packages/sdk/src/schema.graphql`; SHA-256 `cc4263f66d6e79f188b1e6b08af5f0fe8dd32dd3c0cdae3c070606e8d1e5e0eb`.
- Parsed four JSON manifests, skill YAML frontmatter, and invocation policies. Claude's explicit list matches all **seven** discovered skill directories. New validation is explicit-only in both agent policies; existing setup/migration and lifecycle policies remain unchanged.
- Version fields remain aligned at `0.6.0`; this work does not publish a release.
- Confirmed the existing five tracker placeholders and Wayfinding/Spine insertion markers, new local reference paths, and both README invocation examples. Setup, migration, and tracker templates are unchanged.
- Native `claude plugin validate .`, `claude plugin validate .claude-plugin/plugin.json`, and `claude plugin validate skills` passed. These are component/manifest checks, not installed skill invocation.
- `git diff --check` and a whitespace check covering the new untracked files passed.

An independent reviewer checked the product changes, query interpretation, scope, and packaging and found no actionable defects. That review preceded this evidence note; the main agent checked the note against the actual outputs.

## Pending live acceptance

Run the scenarios in a scratch Linear project using permitted GraphQL access in fresh Codex and Claude Code sessions. Verify actual settings reads, permissions and field availability, pagination/error responses, effective branch-rule behavior, installed skill discovery and explicit invocation, and the absence of local/remote writes.

The inspected schema has no documented read field for Git attachment display or repository-specific GitHub installation coverage. The skill checks for supported live fields and otherwise reports manual verification; schema validation does not turn either into verified evidence. No repository configuration was available here for a scoped live audit, and none was invented.

## Commit recheck — 2026-10-04

Restored the host's saved worktree snapshot onto `brad/validate-linear-settings` before committing. Fresh verification passed all 12 repository tests (`python3 -m unittest discover -s tests -p 'test_*.py'`), all 11 audit queries against the recorded schema snapshot, all three native Claude plugin validation commands, JSON/YAML and seven-skill registration checks, invocation policies, version alignment, template placeholders/markers, local links, and staged whitespace checks.

This recheck did not repeat the instruction simulations or perform live API calls. Their evidence and the pending live acceptance above remain unchanged.
