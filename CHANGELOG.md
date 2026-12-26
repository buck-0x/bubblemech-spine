# Changelog

Notable changes to BubbleMech Spine. Versions follow the `version` field in the plugin manifests; each version lists what reached `main` after the previous version change, up to and including the change that set it. Releases before the rename were published as `linear-tracking`.

## 0.16.0 (2026-12-26)

- New skill `coordinate-sessions`: one coordinator per clone selects the issues, briefs a worker session for each, checks every result against GitHub and Linear, and reports. It runs only when you ask for it. ([#29](https://github.com/buck-0x/bubblemech-spine/issues/29))
- A contract can opt in with a `## Coordination` section. With it every session, dispatched or not, follows three rules: standing authority is read before anything is asked, a declared shared resource is leased before it is used, and local resources are derived by the section's rule.
- The leases are taken with `templates/agent-lease.sh`, `lease.sh` from `buck-0x/harness-plugin` copied byte for byte. It is installed in the consuming repository only with the section.
- `setup-linear-tracking` gains step 5f, which offers the section; the default is no.
- `migrate-linear-tracking` proposes the section's marker, the section with the script as one opt-in defaulting to no, and a replacement for an installed script that differs from the plugin's. It reports a repository's own coordinator and never writes over it.
- `validate-linear-settings` gains two local rows: the section parses, and the installed script equals the plugin's. Both read `N/A` without the section.
- Known limit: on a record that names another lease, the script's `list` prints it under the name it carries and exits 0 instead of reporting `error`. Every operation that grants or guards an effect still fails closed, and sessions never conclude from `list` that a resource is free.
- No live Linear, Codex, or multi-session check has been run for this release; `tests/coordination-validation.md` records what was and was not run.
- An installed contract needs no change. A repository opts in through setup or migration.

## 0.15.0 (2026-12-26)

- A CI check fails a pull request that edits a spec's frozen region: the first `##` heading through the line before `## Deviations`. The header block and `## Deviations` stay editable, and blank-line changes and headings inside code fences do not count. `templates/validate-spec-freeze.py` compares each spec under a `specs/` folder in `docs/` at the pull request's base with its head; a renamed spec is compared old path to new path. `templates/spec-freeze.yml` runs it on `pull_request` and `merge_group`, with the script read from the base branch so a pull request cannot switch off its own check. ([#46](https://github.com/buck-0x/bubblemech-spine/pull/46))
- A spec counts as frozen once it exists at the base, which stands in for the contract's rule that a spec freezes when its parent issue is created. New and deleted specs are not checked. An administrator can merge past the check for a spec that has no parent issue yet.
- The check is advisory until an administrator makes the `validate-spec-freeze` job a required check. A pull request can still edit the workflow file itself, and a rename rewritten past git's similarity threshold passes as a delete plus an add.
- `setup-linear-tracking` installs both files in every repository; `migrate-linear-tracking` proposes each one that is missing or differs. Pushing the workflow file needs the `workflow` token scope (`gh auth refresh -s workflow`).
- An installed contract needs no change.

## 0.14.0 (2026-12-21)

- One rule now says which copy of the GraphQL reference a session reads, stated once at the top of `references/graphql.md`: a session with the plugin reads the plugin's copy in every repository it works on, target repositories included, and the installed `docs/agents/linear-graphql.md` is a generated file for sessions without the plugin. Before, `linear-tracking` and `references/target-repo.md` read the target's installed copy, `orient-spine` read the repository's copy and fell back to the plugin's, and each listed what an older copy lacked. ([#44](https://github.com/buck-0x/bubblemech-spine/pull/44))
- Migration refreshes an installed copy with no gate line when the file is an earlier revision of the reference that nobody edited, and asks only about a file it does not recognise. Before, every copy that differed from the plugin's was a flagged item at the gate. `scripts/contract_upgrade.py graphql-copy <file>` prints `missing`, `current`, `older` or `unrecognised`, reading the whole-file hashes in the new `scripts/known-graphql.txt`; `record-graphql` lists the reference after an edit.
- `setup-spine` no longer appends a `## Spine` section to an installed copy. It writes a missing copy, replaces one nobody edited whole, and leaves an edited one as it is and says so.
- The reference cites other plugin files as the plugin's, the status Action template included, since a session without the plugin reads it in a repository where those paths do not exist.
- An installed contract needs no change. Migration refreshes installed copies of the reference.

## 0.13.2 (2026-12-21)

- Migration's Provision step now lists every Linear object it may create, projects first: the home project, each folder project approved for creation, labels, the Needs Human state, stage states, the scope label, and promotion path statuses. Before, a promotion path status approved for creation was never created, and a new folder project was created while the config files were being written, after the point where a failure stops the run. ([#41](https://github.com/buck-0x/bubblemech-spine/pull/41))
- A project that cannot be confirmed or created, home or folder, stops a migration before any file is written. A promotion path status that cannot be created leaves the path declined: no multi-row path section is written, the one-row path stays, and the report carries `SYNC-TODO: promotion path not configured`. The gate lists each path status and each folder project to create; declining a path status without mapping its step to an existing state declines the path the same way.
- At the end of a migration in a repository without a spine, migration asks whether the repository should have one and runs `setup-spine` on a yes, as setup does. Before, it told the person to run the skill themselves.
- `references/graphql.md`: the issue history recipe selects `updatedAt` and dates entries as the status Action does, and no longer calls the `IssueHistory` fields unconfirmed; they were read on a live team on 2026-11-17. A test now compares every query the Action's Linear client sends with the reference.
- `references/fundamentals.md` introduces its sections as the principle and ten invariants.
- An installed contract needs no change.

## 0.13.1 (2026-12-21)

- The status Action (`templates/status_action.py`) reads a scope label recorded as the `override:` value of the contract's `Scope label` line. Before, it read only the leading `scope:release`, so an issue carrying the team's own release label was moved along the promotion path as implementation work. An override reading `none` still means the leading label; an override the Action cannot read (no backticks, empty, or wrapped onto the next line) stops it with a contract error that names the line. ([#39](https://github.com/buck-0x/bubblemech-spine/pull/39))
- A contract without a `## Completion scope and release stages` section reads as release tracking off in the status Action, as the lifecycle skill and the settings audit already read it. Before, the Action treated an issue labelled `scope:release` as release scope and left its status alone; on such a contract it now moves that issue like any other.
- A contract whose release tracking is `off` no longer needs a `Scope label` line. Before, the Action stopped with a contract error, and the simple example contract (`docs/examples/issue-tracker.simple.md`) did not parse.
- Migration no longer reports a repository's own claim staleness window in the Spine section as a local customization. The line is a value line in `references/contract-upgrade.md`: reported only when absent.
- A contract rendered from the template needs no change. A repository gets the new script through migration, which proposes replacing an installed `.github/scripts/status_action.py` that differs from the template.

## 0.13.0 (2026-12-18)

- The tracker contract can name the environment variable that holds the Linear personal API key: an optional `API key variable` line under "Where issues live", such as ``- API key variable: `ACME_LINEAR_API_KEY` ``. A personal key belongs to one workspace, so a developer with two workspaces could not make the one hardcoded `LINEAR_API_KEY` right for every repository. A contract without the line reads as `LINEAR_API_KEY`, so existing contracts work unchanged. ([#40](https://github.com/buck-0x/bubblemech-spine/pull/40))
- The GraphQL base invocation in `references/graphql.md` reads the line itself and accepts only a plain environment variable name (`^[A-Za-z_][A-Za-z0-9_]*$`). A line that is anything else stops the call and is never used as a name or placed in a command; `validate-linear-settings` reports it as `FAIL` in the new `API key variable / local` row. When the named variable is unset, the message names that variable, and no other variable's key is sent.
- `setup-linear-tracking` accepts a variable name and writes the line, with `LINEAR_API_KEY` when none is given; it asks only when the GraphQL rung is needed and `LINEAR_API_KEY` is unset. `migrate-linear-tracking` proposes the line for a contract that lacks it, and the reworded second rung of "How to talk to Linear".
- To use another variable in a repository that already has a contract: add the line to `docs/agents/issue-tracker.md`, and re-copy `references/graphql.md` to `docs/agents/linear-graphql.md`, because an older copy sends `$LINEAR_API_KEY` whatever the contract says. Every developer on that repository then exports the key under the named variable.

## 0.12.2 (2026-12-17)

- The spine check (`templates/validate-spine.py`) accepts a `(superseded by ...)` or `(withdrawn ...)` marker inside a Vocabulary row's last cell, where the table shows it. Before, only a marker after the row's closing pipe passed, and Markdown does not render that one. Both placements pass now; `amend-spine` puts the marker inside the cell. ([#37](https://github.com/buck-0x/bubblemech-spine/pull/37))
- The spine check rejects an `Edited` log bullet for a statement whose line gains a retirement marker. Before, an amendment could withdraw or supersede a `P` or `C` statement under an `Edited` bullet, so the statement left the `AGENTS.md` block without the major version a retirement needs. An edit that only quotes `(withdrawn` or `(superseded by` in a statement is rejected too, because a line carrying either is read as retired. An edit that removes a marker, real or quoted, is rejected as well: it would put a retired statement back in force at a patch version.
- The spine check rejects an `AGENTS.md` block that holds two lines for one statement. Before, only the last line for an ID was compared, so a line that differed from the spine passed when a matching line followed it.
- The spine check reads a plain `- P-1. text` statement the same way in the spine and in the `AGENTS.md` block. Before, a spine written without bold IDs could never match its block.
- The spine check rejects a spine file that holds statement lines inside an HTML comment, such as the template's comment left in after setup: `<file> has statement lines inside an HTML comment; remove the comment`. Before, those lines were read as statements: the template's comment failed with "duplicate statement ID", and a commented line with an unused ID passed as a statement. If the base branch already holds such a comment, every amendment fails, and the message says an administrator must merge the comment's removal without the check.
- Spaces after a statement or a Vocabulary row are not part of it. Before, a row with trailing spaces could not be retired with the marker after its closing pipe.
- `amend-spine` no longer offers to trim the `AGENTS.md` block to 40 lines. The check requires every live `P` and `C` statement, so a trimmed block failed it; the skill now says when the block passes 40 lines. Re-copy the template to `.github/scripts/validate-spine.py` in each repository with a spine.

## 0.12.1 (2026-12-17)

- The spine check (`templates/validate-spine.py`) requires a superseded statement and its log bullet to name the same replacement. Before, it checked only that each named a new statement, so an amendment adding A-10 and A-11 could mark A-1 `(superseded by A-10 ...)` while the log said `- Superseded A-1 by A-11:`. A statement with two `Superseded` bullets is rejected too. Re-copy the template to `.github/scripts/validate-spine.py` in each repository with a spine. ([#34](https://github.com/buck-0x/bubblemech-spine/pull/34))

## 0.12.0 (2026-12-17)

- Migration now compares an installed contract with the templates block by block and proposes every block the contract lacks or holds in an older template wording. New `references/contract-upgrade.md` and `scripts/contract_upgrade.py`. ([#30](https://github.com/buck-0x/bubblemech-spine/pull/30))
- A feature set is approved whole and written as whole blocks. A block in local wording is kept unless it is approved on its own line.
- The cross-repository set is no longer applied clause by clause.
- Migration's contract-text step needs `python3` 3.10 or later.
- Do not make the hand edit the 0.11.3 entry describes; run migration, which proposes that block. If you already made it on a contract from before 0.11.0, the "Reconcile the Deviations section" block now reads as a local customization and is kept by default: approve it by its own id.
- On a contract current at 0.11.2 that block is the only difference, and the manifest can list it under "cross-repository text", because feature sets share it. Declining that line reports `SYNC-TODO: cross-repository text not installed` even though only this block is out of date.

## 0.11.4 (2026-12-17)

- The spine check (`templates/validate-spine.py`) reads a statement's continuation lines, in the spine and in the generated `AGENTS.md` block. Before, it compared only the first line, so a wrapped statement could change with no log bullet. Rewrapping a statement without changing its words is not an edit. ([#33](https://github.com/buck-0x/bubblemech-spine/pull/33))
- The spine check compares the `AGENTS.md` block with the spine at ratification too. Before, it checked only the block's version marker, so a first spine could merge with missing or stale `P` and `C` lines or no closing marker. Re-copy the template to `.github/scripts/validate-spine.py` in each repository with a spine. ([#33](https://github.com/buck-0x/bubblemech-spine/pull/33))

## 0.11.3 (2026-12-16)

- Retirement's frozen-region check finds a renamed spec's baseline. With `--before`, `git log --follow` stopped at a rename made after the parent issue was created, so the check fell back to the commit that added the file and then read it under its new name. The template now looks up the baseline commit and the file's path at that commit together, and reports `SYNC-TODO: spec baseline unreadable for <spec path>` instead of comparing when that read fails. Template changes do not reach installed contracts: in each tracked repository, replace the "Frozen-region check" bullet in `docs/agents/issue-tracker.md` with the template's. ([#32](https://github.com/buck-0x/bubblemech-spine/pull/32))

## 0.11.2 (2026-12-16)

- The spine check (`templates/validate-spine.py`) counts an `AGENTS.md` change as a spine amendment only when the generated spine block, from `<!-- spine:begin` to `<!-- spine:end -->`, differs. A pull request that edits only the `linear-tracking` block or other guidance in `AGENTS.md`, with or without `docs/agents/issue-tracker.md`, no longer fails for a missing spine log entry or an unrelated path. Re-copy the template to `.github/scripts/validate-spine.py` in each repository with a spine. ([#31](https://github.com/buck-0x/bubblemech-spine/pull/31))

## 0.11.1 (2026-12-11)

- Renamed the plugin from `linear-tracking` to `bubblemech-spine`. Skill names are unchanged; the Codex namespace is now `$bubblemech-spine:`. Uninstall the old plugin, install the new one, and re-run `migrate-linear-tracking` in each tracked repository so its `AGENTS.md` pointer names the new namespace, and re-copy `templates/home-block.agents.md` into any home repository that has the old block.
- Rewrote the README as an overview. Reference material moved to `docs/guide.md` and the acceptance scenarios to `tests/README.md`.
- Added the BubbleMech plugin icon for both agents and a README header.
- Added `CONTRIBUTING.md`, `SECURITY.md`, this changelog, issue and pull request templates, and a CI workflow that runs the unit tests.
- Migration's promotion path set now names ten blocks that 0.9.0 reworded or added: the to-spec "Commit the spec file alone" step, "Repo links outlive branches", Retiring's "Reconcile the Deviations section" step, the Spine section's "Amend only at events" bullet, the Team settings paragraph, the "A to-spec parent is" definition, two Entry evidence paragraphs, the Closure route's "An implementation PR that merges" bullet, and the Feature pattern paragraph. It also says which bullet holds the blocker rule. The lifecycle skill no longer describes a contract by plugin version. ([#27](https://github.com/buck-0x/bubblemech-spine/pull/27))

## 0.11.0 (2026-12-09)

- Cross-repository parents: a spec in a lead repository can own tickets that land in other repositories, each carrying a `Lands in:` line. New `references/cross-repo.md`. ([#23](https://github.com/buck-0x/bubblemech-spine/pull/23))
- `orient-spine` can sweep the repositories a home repository points at into one briefing, and shows work led elsewhere and blocked across repositories.
- The settings audit gains cross-repository rows; migration proposes the cross-repository edit set.

## 0.10.0 (2026-12-02)

- Target repository resolution: every skill works against the repository a change lands in, not the directory the session started in, so a home repository can drive work in other repositories. New `references/target-repo.md`. ([#20](https://github.com/buck-0x/bubblemech-spine/pull/20))
- Folder projects: a `linear-project.md` file names the Linear project for a folder's new work. New `references/folder-projects.md`.

## 0.9.1 (2026-12-01)

- Aligned the superpowers integration with superpowers 7.0.2. ([#19](https://github.com/buck-0x/bubblemech-spine/pull/19))
- Recorded the mattpocock-skills binding check against upstream 1.3.2. ([#18](https://github.com/buck-0x/bubblemech-spine/pull/18))

## 0.9.0 (2026-11-28)

- Promotion path, phase 1: issue statuses follow work across several branches, and an optional GitHub Action keeps them true to Git from merges, promotions, tags, releases, and deployments. ([#17](https://github.com/buck-0x/bubblemech-spine/pull/17))

## 0.8.0 (2026-10-28)

- The Linear team is derived from the repository's project instead of asked for, and work may come from any project on that team. ([#15](https://github.com/buck-0x/bubblemech-spine/pull/15))
- Setup, migration, and the settings audit read an optional GitHub repository property (`linear-team`, optionally `linear-project`) as a default and drift check.
- Repository links in Linear use commit permalinks or default-branch paths so they outlive branches. ([#13](https://github.com/buck-0x/bubblemech-spine/pull/13))
- Added the MIT license. ([#14](https://github.com/buck-0x/bubblemech-spine/pull/14))

## 0.7.0 (2026-10-26)

- Aligned the mattpocock-skills binding with upstream 1.3.1. ([#10](https://github.com/buck-0x/bubblemech-spine/pull/10))
- Completion scope: implementation completion is distinguished from accepted release, with optional release stages and the `scope:release` label. ([#12](https://github.com/buck-0x/bubblemech-spine/pull/12))
- Aligned the superpowers integration with superpowers 7.0.0. ([#11](https://github.com/buck-0x/bubblemech-spine/pull/11))
- Spine merge queues are required only on GitHub Enterprise; other plans use strict required checks. ([#8](https://github.com/buck-0x/bubblemech-spine/pull/8))
- Added the read-only `validate-linear-settings` audit. ([#7](https://github.com/buck-0x/bubblemech-spine/pull/7))
- Spine amendments are serialized and validated by a required check. ([#6](https://github.com/buck-0x/bubblemech-spine/pull/6))

## 0.6.0 (2026-10-03)

- Added the framework-neutral `linear-tracking` lifecycle skill for start, waiting for input, resume, and completion, including required automated PR reviews. ([#5](https://github.com/buck-0x/bubblemech-spine/pull/5))

## 0.5.0 (2026-09-30)

- Codex plugin packaging; `AGENTS.md` became the shared instructions file for both agents.

## 0.4.0 (2026-09-21)

- Every tracked repository requires a Linear project; team-level tracking was retired. ([#3](https://github.com/buck-0x/bubblemech-spine/pull/3))
- The repository installs as a Claude Code plugin marketplace.

## 0.3.0 (2026-09-20)

- Added the project spine: `setup-spine`, `orient-spine`, and `amend-spine`. ([#2](https://github.com/buck-0x/bubblemech-spine/pull/2))
- Spec deviations are recorded as work proceeds and reconciled at retirement. ([#1](https://github.com/buck-0x/bubblemech-spine/pull/1))
- Added the Linear binding for `/wayfinder`.
- Specs and plans retire to Linear Documents when their work completes.

## 0.2.0 (2026-08-27)

- Added `migrate-linear-tracking`, with retrofit, superpowers, and `.scratch` ticket lanes.
- The Linear project became optional, and the tracker contract gained a slot for wayfinding operations.

## 0.1.0 (2026-08-24)

- First release: the fundamentals reference, GraphQL recipes, the Linear tracker contract template for mattpocock-skills, and `setup-linear-tracking`.
