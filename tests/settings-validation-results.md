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

## Team, repository property, and extra work project rows, 2026-10-26

Scope: the `Team / project`, `Team / repository property`, and `Extra work projects / team` rows, the "Repository property" `gh` reads, and the team derivation they audit. No Linear calls were possible (no `LINEAR_API_KEY` and no authorized Linear MCP in this environment); no GitHub writes were made.

Actually executed:

- The reference's `gh` reads with `gh` 2.101.0, signed in as an organization member: repository metadata returned `{"fork":false,"owner_type":"Organization"}` for an organization repository and `{"fork":false,"owner_type":"User"}` for a personal-account one; the organization schema returned one `linear-team` definition (`value_type` `string`); repository values returned `[]` with no value set; a personal-account name and a non-member organization returned HTTP 404 from the schema read; an invalid token made `gh api` exit 1 with `Bad credentials`. The recorded output shapes in `references/settings-validation.md` come from these runs. No repository with a `linear-team` value set was available, so a set value was not observed.
- A shell harness following the reference's steps in scratch repositories produced the expected outcome for six variants: organization repository with the schema but no value (`N/A: no linear-team value`), personal-account origin (`N/A: organization-only`), no origin (`N/A: no GitHub origin`), an undefined `linear-project` (`N/A: organization defines no linear-project property`), `gh` absent from `PATH` (`UNVERIFIED: install the GitHub CLI`), and `gh` signed out (`UNVERIFIED: run gh auth login`). The harness models the written steps; it is not an agent invocation.
- All 42 GraphQL documents in `references/graphql.md` and `references/settings-validation.md`, including the new project search, project-teams lookup, and extra-projects recipe, validated with `graphql-core` 3.3.1 against Linear's public schema (SHA-256 `20061a8427b66237c3e850775ddf0450b6d2de73a6250735d5e6b17070d4f7c8`, fetched 2026-10-26). This checks shape, not live permissions.

Simulated: an isolated agent applied the skill and reference to cases 15 to 21 of `tests/settings-validation-scenarios.md` on the first draft. Every row verdict matched its required outcome. It found three wording gaps, fixed before commit: the property row gave no next step for either stale side, an extra was checked only against the stale team during a team move, and a clone with no `origin` and no `gh` came out `UNVERIFIED` rather than `N/A`. A second isolated agent then re-ran cases 16 to 19 and 21 on the committed text: every row matched. Its follow-ups, also fixed: the property row's next step now keys on the `Team / project` verdict (the old wording overlapped for multi-team projects), an extra off the corrected team is a split `WARN` with a migration next step, the validate skill's `gh` sentence covers a clone with no GitHub `origin`, and case 16 now records that its branch sample cannot be in scope. An independent PR review confirmed the three behavior claims and that each feature commit reverts alone with tests passing; its ordering and edge findings were fixed in the same commits (see the spec's Deviations section).

Pending live acceptance: run cases 15 to 21 against a scratch Linear project and a scratch organization repository with `linear-team` set, in fresh Codex and Claude Code sessions, and confirm the audit's trace holds only GET requests.

Follow-up, 2026-10-26: when `Team / project` fails, the audit now says its team-scoped rows describe the contract's stale team and, for a single-team project, repeats them on the project's team as split rows, so a simulated team move surfaced the missing stage status, scope label, and override before migration. Simulated only.

## Folder project and shared line rows, 2026-12-01

Scope: the six rows `Folder projects / local`, `Folder projects / entry branch`, `Folder projects / team`, `Folder projects / contract text`, `Shared line / local`, and `Shared line / project`, the `AuditSpecPermalinks` query, the three status Action failure lines in "Status Action reports", and the skill's question about which repository was meant (cases 34 to 39 of `tests/settings-validation-scenarios.md`). No Linear calls were made (no Linear token and no Linear MCP use in this run), and no GitHub call reached a real repository.

Actually executed:

- `python3 -m unittest discover -s tests`: 700 tests, `OK`. Among them `ValidationTest` in `tests/test_folder_project_contract.py`: `test_rows_exist`, `test_results`, `test_action_failure_lines_are_listed`, `test_glossary_follows_the_new_rules`, `test_skill_lists_the_rows_and_asks_for_its_repository`, and `test_scenarios_cover_each_row`. These pin the row text, not an audit's behavior.
- Case 34's local judgment, in part: the status script's `folder_projects` on a scratch repository gave the root, nested (naming the outer file), placeholder, and no-project-line failures with the reasons the row tells the audit to use, ignored a same-named file without the heading, and `Git.tracked` left out an untracked file. The row's `WARN` cases (a file naming the home project, an extra, differing shared lines) are the audit's own and were not run.
- Case 35's command, in part: `git diff --name-status origin/main -- ':(glob)**/linear-project.md'` gave `A` and `M` as the row reads them, and `fatal: bad revision` with exit 128 when the ref is missing, which the row maps to `UNVERIFIED`. One file on each side at once (one deleted, one added) came out as a single `R057` line, which the row does not read. The row now states the command with `--no-renames`, which printed the `A` line and the `D` line for that pair and the same `A`, `M`, and missing-ref results; see "Defect, fixed" in `tests/folder-project-validation.md`. After the pull request's review the row also tells a removed file from an added one with `git log --oneline -1 <remote>/<entry branch> -- <path>`, which printed the removing commit for the first and nothing for the second on scratch repositories, and the skill and the procedure now agree on the one fetch; see "Review of the pull request, fixed" there. The fetch itself was not run as part of an audit. A second review changed both commands: the comparison is now `git -c core.quotePath=false diff --no-renames --name-status ...`, and the history check is `git log --oneline -1 --full-history HEAD..<remote>/<entry branch> -- <path>`, so a removal from before the work tree's commit no longer reads as a removal; rerun on scratch repositories, they gave the same `A`, `M`, `D`, and missing-ref results, the removing commit for a file removed since the cut, and nothing for one added back. The row now reports an unclear remote as `UNVERIFIED` and asks nothing; that was not run. See "Second review of the pull request, fixed" there.
- Case 38's reading: the status script read `yes`, `` `YES` ``, and `Yes` as shared and `sometimes`, an unexpanded placeholder, and an absent line as not shared, which is how the row says the audit compares the value.

Simulated: none of cases 34 to 39 was run as an agent applying the skill. No GraphQL document was validated against a schema in this run; the 2026-10-26 validation covered the documents that existed then, not `AuditSpecPermalinks` or the changed recipes.

Pending live acceptance: cases 34 to 39 in fresh Codex and Claude Code sessions against a scratch Linear team with two projects, one archived or moved project, and a scratch organization repository; `AuditSpecPermalinks` run once with `LINEAR_API_KEY` against a project holding an issue whose permalink names another repository, with its page size and complexity recorded; and the audit's trace confirmed to hold only reads.

## Cross-repository rows, 2026-12-08

Scope: the `Lands-in lines`, `Cross-repository text / contract`, and `App reach` rows, the `AuditLandsInLines` query, the `## Orientation warnings` glossary, and the two widened Status Action entries (cases 40 to 46 of `tests/settings-validation-scenarios.md`). No Linear call was made (by your human partner's instruction), and no GitHub call reached a real repository.

Actually executed: `python3 -m unittest discover -s tests`, `OK`, including `tests/test_cross_repo_contract.py`, which pins each row's text, the glossary entries, and the case list. These pin the text, not an audit's behavior.

Simulated: an isolated agent applied the skill and reference to cases 40 to 46 with JSON files standing in for every Linear reply. Every case gave its expected verdict. It found that the `FAIL` of `Cross-repository text / contract` named no next step, and a missing full stop in the `spec in another repository` entry; both were fixed before commit. Its open questions (what counts as an installed section, a partial status Action install) are in `tests/cross-repo-validation.md`. `AuditLandsInLines` was not validated against a schema.

Pending live acceptance: cases 40 to 46 in fresh Codex and Claude Code sessions against a scratch Linear workspace with two teams, one of which the status Action's app is not granted; `AuditLandsInLines` run once with its page size recorded; and the audit's trace confirmed to hold only reads.
