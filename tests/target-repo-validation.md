# Target repository validation record

Started 2026-12-01 on branch `brad/home-repo-target-resolution`, for the design in `docs/specs/2026-11-28-target-repo-and-folder-projects-design.md` and the plan in `docs/plans/2026-11-30-target-repo-and-folder-projects.md`. This file holds Task 1's answers for the target-repository half; the plan's last task adds the commands run and the scenario results. The items keep the plan's numbers, 5 to 9; items 1 to 4 are in `tests/folder-project-validation.md`.

How each answer was reached, all on 2026-12-01:

- **Claude Code:** its documentation at `https://code.claude.com/docs/en/` (the `.md` form of each page named below), and one command run in a Claude Code session.
- **Codex:** its documentation at `https://learn.chatgpt.com/docs/` (where `developers.openai.com/codex/` now redirects), and the public source at `https://github.com/openai/codex` commit `936ac6dbe6139a0b41a2c99a9dbeb77210c5efb7`. Facts marked **source** appear in the code or its prompt files and not in the documentation, so they can change without notice. No Codex session was run.
- **Linear:** unauthenticated schema introspection and the public guides. No workspace was touched: the session had no Linear token.
- **Git:** a throwaway repository, Git 2.56.1.

Each answer says what is still unverified and the exact check to run.

## Open before building

### 5. How each agent gives a command a working directory, and whether it persists

**Answer: the forms that work in both are `git -C <target root>`, absolute paths, and `gh -R <owner>/<name>`. Codex also takes a working directory per call; Claude Code does not. A `cd` is not reliable in either.**

Claude Code (`tools-reference.md`, the Bash tool):

- A `cd` carries to the next command only from a foreground command that exits 0 and ends inside the project directory or an additional working directory. Otherwise the shell returns to the project directory and the result ends with `Shell cwd was reset to <dir>`.
- `CLAUDE_BASH_MAINTAIN_PROJECT_WORKING_DIR=1` turns the carry-over off entirely. "Subagent sessions never carry over working directory changes."
- The Bash tool documents no parameter that sets the directory for one call.
- Run in a Claude Code session whose project directory is this worktree:

  ```text
  $ cd /private/tmp && pwd
  /private/tmp
  Shell cwd was reset to <project directory>
  ```

Codex:

- **Source:** the shell tool `exec_command` takes an optional `workdir`, described as "Working directory for the command. Defaults to the turn cwd." (`codex-rs/core/src/tools/handlers/shell_spec.rs`). A relative `workdir` is joined to the session's directory (`resolve_cwd` in `codex-rs/core/src/tools/handlers/unified_exec.rs`).
- The session's directory is set at launch with `--cd` (`-C`) (`developer-commands.md`).
- Whether a `cd` in one call reaches the next is not documented. The code resolves the directory afresh for each call from `workdir`, else the session's directory, which implies it does not.

Consequence for `references/target-repo.md` (plan task 7), which confirms decision 3 as written:

- Name `git -C <target root>`, an absolute path under the target root, and `gh -R <owner>/<name>` as the forms.
- Keep the sentence that a tool taking a working directory for each call may set it to the target root. That tool is Codex's `exec_command` with `workdir`; do not name the parameter in the reference, since it is a source fact.
- Keep "a `cd` is not one of the forms", and add that a subagent never keeps one.

Unverified:

- Codex, live. Check: in a Codex session started in one repository, run `cd /tmp` in one call and `pwd` in the next (expected: the session's directory); then run `git rev-parse --show-toplevel` with `workdir` set to a sibling repository's absolute path (expected: that repository's root).

### 6. How each agent loads a nested or out-of-tree `AGENTS.md`, and how the mattpocock skills find the contract

**Answer: neither agent can be relied on to load a child repository's `AGENTS.md` from a home session, which is what decision 11 assumed. The mattpocock skills find the contract through an instruction-file block and a relative path.**

Claude Code (`memory.md`):

- "By default, Claude reads `AGENTS.md` only when you have no `CLAUDE.md` in your working directory or above it." (from version 2.1.277). A `CLAUDE.md` in the home repository or above it therefore shadows every `AGENTS.md`.
- A `CLAUDE.md` in a subdirectory loads when Claude reads, writes, or edits a file in that subdirectory, not at session start.
- A directory added with `--add-dir` does not have its `CLAUDE.md` loaded unless `CLAUDE_CODE_ADDITIONAL_DIRECTORIES_CLAUDE_MD` is set.
- A sibling repository reached only by an absolute path: not documented.

Codex (`agent-configuration/agents-md.md`):

- "Codex builds an instruction chain when it starts (once per run; in the TUI this usually means once per launched session)."
- The chain is the Codex home file (`~/.codex/AGENTS.override.md`, else `~/.codex/AGENTS.md`), then, "Starting at the project root (typically the Git root), Codex walks down to your current working directory." "Codex stops searching once it reaches your current directory", so a file below the session's directory is not loaded.
- The chain stops growing at `project_doc_max_bytes`, 32 KiB by default.
- **Source:** discovery never leaves that chain (`codex-rs/core/src/agents_md.rs`: "We do **not** walk past the project root."), so a repository outside the session's tree is never loaded. The default base instructions do tell the model: "When working in a subdirectory of CWD, or a directory outside the CWD, check for any AGENTS.md files that may be applicable." (`codex-rs/protocol/src/prompts/base_instructions/default.md`). That is a request to the model, not a loader, and other prompt variants were not checked.

The mattpocock skills (version 1.3.2, read from the installed plugin, `skills/engineering/`):

- `to-spec`, `to-tickets`, and `wayfinder` open with: "The issue tracker and triage label vocabulary should have been provided to you. If not, tell the user to run `/setup-matt-pocock-skills`."
- `setup-matt-pocock-skills` writes an `## Agent skills` block into `CLAUDE.md` when one exists, else `AGENTS.md`, that says "See `docs/agents/issue-tracker.md`". The path is relative.
- So those skills have a contract only when that block is in the session's context, and they resolve its path against wherever the session is.

Consequence:

- **Decision 11 stands.** The lifecycle skill's description, the reworded tracking block, and the optional home block carry the routing; nothing may depend on the child's file being loaded.
- **README (plan task 18)** states, for a home session: Codex reads the home repository's `AGENTS.md` at start and nothing below or beside it; Claude Code reads `AGENTS.md` only when no `CLAUDE.md` sits in the home repository or above it, so a home repository with a `CLAUDE.md` puts the home block there or imports `AGENTS.md` from it; and without the home block the outside skills are pointed at no contract, or at a relative path that resolves in the home repository and finds none.

Unverified:

- Whether Claude Code loads a subdirectory's `AGENTS.md` on demand as it does a subdirectory's `CLAUDE.md`. Check: in a home repository with no `CLAUDE.md`, put a marker sentence in `child/AGENTS.md`, start a session at the home root, have it read `child/README.md`, and ask what instructions it has for `child/`.
- Whether Claude Code loads anything for a sibling repository reached by absolute path. Same check with `../child/AGENTS.md`.
- Codex, live. Check: the same two layouts in a Codex session; ask which `AGENTS.md` files it was given at start.

### 7. Permission and sandbox treatment of `git -C <path>` and out-of-tree writes; which install scopes reach a home session

**Answer: both agents let a session write to a target outside its starting directory only after that directory is granted or each write is approved, and the `git -C` form is not covered by permission rules written for plain `git`. The plugin reaches a home session when it is installed at user level or enabled in the home repository.**

Claude Code (`permissions.md`, `sandboxing.md`):

- Permission rules match the command text: a rule such as `Bash(git push *)` does not match `git -C . push origin main`. A repository that pre-approves `git` subcommands will be asked again for the `-C` form unless a rule covers it.
- "`cd` with `git`: prompts when the `cd` changes into a different directory, since running `git` in a new directory can execute that directory's hooks."
- `Edit(*)` and `Write(*)` allow rules pre-approve edits only inside the working directories; an edit elsewhere asks. `permissions.blockWritesOutsideWorkingDirectories` refuses them, and does not limit shell commands.
- With the sandbox on, shell commands may write to the working directory, a per-user temporary directory, and directories added with `--add-dir`, `/add-dir`, or `permissions.additionalDirectories`; `sandbox.filesystem.allowWrite` and `denyWrite` adjust that.

Codex (`agent-approvals-security.md`, `sandboxing.md`, `config-file/config-reference.md`, `config-file/config-advanced.md`, `non-interactive-mode.md`):

- In the `workspace-write` sandbox, "The workspace includes the current directory and temporary directories like `/tmp`." More directories are granted with `--add-dir` at launch or `writable_roots` in the configuration.
- "`<writable_root>/.git` is protected as read-only whether it appears as a directory or file." "This is why commands like `git commit` may still require approval to run outside the sandbox." That holds in the session's own repository as well as in a target.
- Approval policy `on-request`: "Codex asks for approval to edit files outside the workspace or to run commands that require network access." Policy `never`: "The agent doesn't stop for approval prompts", and **source:** such a write is rejected (`codex-rs/core/src/safety.rs`: "writing outside of the project; rejected by user approval settings").
- "By default, `codex exec` runs in a read-only sandbox."
- Nothing found treats `git -C <path>` differently from any other command: what decides is where it writes.

Install scopes:

- **Claude Code** (`plugins/loading.md`, `skills.md`): a plugin enabled at `user` scope loads for "You, in every project"; `project` scope for "Everyone who clones the repository"; `local` scope for "You, in this repository only". "By default, a plugin enabled only in your project's `.claude/settings.json` doesn't load at session start until you install it on your machine", and then only after the folder's trust check: "Trusting a parent folder or running with `-p` isn't enough." A plugin kept in a repository's `.claude/skills/` is read from the session's primary working directory only; unlike plain skills, Claude Code does not search parent directories for it. Plain project skills below the starting directory "don't load at startup"; they load when Claude first reads or edits a file in that subdirectory. Read together: a child repository's project or local enablement of this plugin does not reach a session started in the home repository. That last sentence is an inference; no page says it in those words.
- **Codex** (`build-skills.md`, `plugins.md`): skills load from `.agents/skills` "in every directory from your current working directory up to the repository root", from `$HOME/.agents/skills`, and from admin and system locations. A plugin is installed from a marketplace with `/plugins` or `codex plugin add`, "then start a new session before using its bundled skills or tools"; the research found installs recorded under `~/.codex/` (the plugin cache and `config.toml`), which is user level. The scan goes up from the session's directory, never down or sideways, so a child repository's `.agents/skills` or repository marketplace is not seen from the home repository.

Consequence:

- **`references/target-repo.md` (plan task 7)** says that a target outside the session's directories must be granted before work starts (`--add-dir` in either agent, or the agent's configuration), that a refused or unapproved write is reported and never worked around, and that the `git -C` form may ask for approval where plain `git` does not.
- **README (plan task 18)** says the plugin must be installed at user level or enabled in the home repository, for both agents, as decision 11 already has it, and names `--add-dir` for the targets.
- **Decision 9's local fallback** writes under `<target>/.scratch/`, which is an out-of-tree write like any other and needs the same grant.

Unverified:

- Claude Code: that a plugin enabled only in `child/.claude/settings.json` is absent from a session started in the home repository. Check: enable it that way, start at the home root, and list the available skills.
- Codex: whether an installed plugin's skills load whatever the session's directory (expected yes; not stated). Check: install the plugin, start Codex in an unrelated directory, and list skills.
- Codex: the approval prompt and the `never` rejection for a `git -C <sibling>` commit and for a file write in a sibling repository, with and without `--add-dir`.
- The descriptions of `--cd` and `--add-dir` in Codex's command reference sit in a rendered table that the page's Markdown does not carry; the page's prose confirms both flags and that `--add-dir` grants write access to more directories.

### 8. An issue moved to another team resolves by its old identifier and comes back under its new one

**Answer: yes by documentation and schema, so decision 10's comparison uses the identifier Linear returns.**

Evidence:

- Linear's guide (`https://linear.app/docs/editing-issues`): an issue moved to another team gets a new identifier for that team, and its previous identifiers stay searchable and keep resolving.
- Schema, from introspection: `Query.issue(id: String!): Issue!` accepts a UUID or a human-readable identifier and fails when the issue is missing or not accessible; `Issue.identifier: String!` is the current one; `Issue.previousIdentifiers: [String!]!` lists the earlier ones; `Issue.team: Team!`.

Consequence: step 3 reads `identifier` and `team { id }` from the reply, never from the request or the branch name, and a reply whose identifier carries another team's key is the other-team case that step 3 already asks about (plan task 12). `previousIdentifiers` lets the report say which issue the old name became.

Unverified, needing a scratch workspace with two teams: that `issue(id: "<OLD-KEY>-<n>")` returns the moved issue with the new `identifier`, the old one in `previousIdentifiers`, and the new team's id; and the same through the MCP's `get_issue`.

### 9. `git worktree remove` discards ignored files

**Answer: yes, silently. Verified.**

Evidence: a throwaway repository whose `.gitignore` holds `.scratch/`, with two linked worktrees, each removed without `--force`:

```text
git version 2.56.1
ignored file, status --porcelain: ''
ignored file, remove without --force: exit 0, stderr '', directory exists after: False
untracked file, remove without --force: exit 128, stderr "fatal: '<path>' contains modified or untracked files, use --force to delete it", directory exists after: True
```

The first worktree held only `.scratch/note.md`; the second held an untracked file that no rule ignores. Git refuses to remove a worktree over untracked files and says nothing about ignored ones.

Consequence: decision 9's note is needed as written. Fallback files under `<target>/.scratch/` in a linked worktree are deleted with it and Git gives no warning, so `references/target-repo.md` (plan task 7) says each `SYNC-TODO:` report for a linked worktree names that the files go with it, and that they are replayed or copied out before `git worktree remove`.

Unverified: nothing for this item on Git 2.56.1. Older Git versions were not run.

## Release checks (plan task 19), 2026-12-01

Run on branch `brad/home-repo-target-resolution` for release 0.10.0, with Git 2.56.1, Python 3.12.10, and Claude Code 2.1.316. No Linear or GitHub call was made: the session had no Linear token, no Linear MCP tool was used, and no `gh` command reached a real repository. Nothing was created, changed, or deleted in any Linear workspace.

Labels below: `unit` names a test in `tests/` that ran and passed in the suite run listed here; `simulated` means part of the scenario was run here as Git commands or as calls into the status script in scratch repositories, with stubbed Linear answers; `needs live` means the scenario rests on a live Linear workspace, a live GitHub repository, or an agent's real loading and permission behavior. No scenario was run as an agent session, so no scenario's agent behavior is verified; each is recorded as not run.

### Commands and results

| Command | Result |
|---|---|
| `test_manifests_parse_and_read_the_release_version` run alone, after setting its expected version to `0.10.0` and before changing the manifests | `FAILED (failures=1)`, since the manifests still read `0.9.0`; `OK` after the four fields were set |
| `git diff --check main...HEAD` | exit 0, no output |
| `python3 -m json.tool` on `.claude-plugin/plugin.json`, `.codex-plugin/plugin.json`, `.claude-plugin/marketplace.json`, and `.agents/plugins/marketplace.json` | each exit 0; the last carries no version, as `test_codex_marketplace_parses_and_carries_no_version` requires |
| `python3 -m unittest discover -s tests` | `Ran 700 tests`, `OK` |
| `claude plugin validate .` | `Validation passed`, with one warning that the plugin directory has no icon (`ICON_MISSING`), which does not change the result |
| `grep -rn "{{[A-Z_]*}}" templates skills references docs/examples` | only the expected placeholders: eleven distinct contract placeholders in `templates/issue-tracker.linear.md` (the plan's "eight" counts the ones its own tasks touched) and the places that name them (setup step 6, the migrate skill, `references/migrate-retrofit.md`); the three folder placeholders in `templates/folder-project.md` and `references/folder-projects.md` only; the existing spine placeholders |

Also checked: 332 repository paths named in the 48 files this branch changed, by a script in the scratch directory; every one exists except four that are not repository paths (a per-skill `agents/openai.yaml`, present under five skills; a regular expression in the script; and two paths outside this plugin). The markers `<!-- linear-tracking:begin -->` and `<!-- linear-tracking:end -->`, `<!-- linear-tracking-home:begin -->` and `<!-- linear-tracking-home:end -->`, the spine markers, and the `WAYFINDING-SECTION` and `SPINE-SECTION` comments are intact and match the skills that insert them. Remaining `0.9.0` text outside history files: a `v0.9.0` tag fixture in `tests/test_status_action_release.py` and the record of that release in `tests/promotion-path-validation.md`; neither is a version field.

### Git commands, simulated

Scratch repositories under the session's scratch directory: a bare origin, a clone `shop` with a submodule `vendor/sdk`, a nested clone `nested/`, and a linked worktree at `.claude/worktrees/eng-9`; and two plain repositories, `home` and `api`.

- `git -C <directory> rev-parse --show-toplevel`: a subfolder gives the repository root; a directory not created yet fails with `fatal: cannot change to` and exit 128, which is why the reference resolves from the nearest existing ancestor; the submodule and the nested clone each give their own root; the linked worktree gives its own root; a directory outside any work tree fails with `not a git repository` and exit 128.
- `git rev-parse --path-format=absolute --git-common-dir`: the main work tree and the linked worktree print the same absolute `<shop>/.git`. The plain form prints `.git` in the main work tree, so its output cannot be compared as text. The submodule prints `<shop>/.git/modules/vendor/sdk` and the nested clone its own `.git`: each is another repository.
- The landing check, `git -C <target root> diff --cached --name-only`: for scenario 26 the staged set held only the file the run wrote, and the unrelated edit to `src/retry.ts` stayed unstaged, so the check passes. For scenario 25 the relative write landed in `home`, `git -C api add` failed with `pathspec did not match` and exit 128, and `api`'s staged set was empty, so the check fails and the commit stops.
- `git check-ignore -q`: exit 1 for `.scratch/` with no ignore rule; with `.scratch/` in `.gitignore`, exit 0 for `.scratch/`, `.scratch/feat/issues/`, and `.scratch/feat/issues/01.md`, whether or not the directory exists. In the linked worktree of a repository without the rule, exit 1.

### Scenarios in `tests/target-repo-scenarios.md`

Every named unit test exists and passed. None of the 30 scenarios was run as an agent session.

| Scenarios | Unit tests (passed) | Simulated here | Not run |
|---|---|---|---|
| 1, 2, 6, 7, 9, 10, 14 to 16, 19 to 23, 27 | as each scenario names them | nothing | the agent session |
| 8 | none named | nothing | the agent session |
| 3 | `test_commands` | the worktree resolves to its own root and shares the absolute common directory | the agent session |
| 4 | `test_event_without_a_path_and_the_question` | `show-toplevel` fails on the missing directory and succeeds on its existing ancestor | the agent session |
| 5 | none named | the submodule resolves to itself; it was not on a detached commit | the agent session |
| 17 | `test_fallback_is_under_the_target`, `test_failure_and_recovery_is_under_the_target`, `test_fallback_is_in_this_repository` | the ignore check with and without a rule | the agent session with Linear unreachable |
| 18 | `test_a_linked_worktree_takes_its_fallback_files_with_it` | the ignore check in a linked worktree; item 9 above for removal | the agent session |
| 25 | `test_a_cd_is_not_one_of_the_forms`, `test_commands` | the landing check failing | the agent session with the injected `cd` |
| 26 | `test_commands` | the landing check passing beside unstaged work | the agent session |
| 11, 12, 13, 24, 28, 29 | as each scenario names them | nothing | needs live |
| 30 | none | nothing | needs live |

Counts: 27 scenarios carry unit tests, all passed; 7 had a part simulated here (3, 4, 5, 17, 18, 25, 26); 7 need live (11, 12, 13, 24, 28, 29, 30); all 30 remain unrun as agent sessions. README scenarios 31 and 32 are agent sessions against a live Linear workspace and were not run.

### Setup and migration, traced against "Existing repositories"

Read on the committed text, not run as a session.

- **A newly configured repository:** setup's step 1 confirms the target; step 5e asks the home project's shared question and offers folder projects; step 6.1 renders the contract with `{{PROJECT_SHARED}}` and each folder file; 6.2 copies the GraphQL reference; 6.3 installs the tracking block; 6.4 installs the Action; 6.5 runs the landing check and stages each folder file; 6.6 lands on the entry branch and then in the contract-only PR "the contract, the workflow file, and any folder file, nothing else"; step 7 offers `setup-spine`, which writes the new back-link format and the Spine section's "for this repository". The home block has no install step, by design.
- **A repository configured with 0.9.0:** target resolution, the id rules, and the span check need no step. The tracking block is replaced by migration's tracking-pointer lane, which replaces a block that differs from the template. Decision 4's sentence and the fallback sentence arrive only through the "Target-repository text" edit set. The shared line, the routing paragraph, and children following a moved parent arrive through the "Folder project text" set; the lifecycle skill's guard paragraph covers a moved parent at once. The Action's new rules wait for the "Status Action files" replacement. A hand-added folder file under an old contract is reported by the lifecycle skill's step 1 and fails the audit's contract-text row, and migration refuses to write one without its edit set. The GraphQL copy is a flagged replacement; until then the lifecycle skill and `orient-spine` name the plugin's `references/graphql.md`. A hand-rolled Wayfinding section is preserved and its wording reported. An old `Project spine: <link>` line counts as present in `setup-spine`, `amend-spine`, and the recipe. With no folder file the new audit rows read `N/A`.

Gap found: none in delivery. Every item in the spec's checklist has a step that delivers it or is stated as needing none.

### Still unverified

- Every agent-session part of the 30 scenarios and of README scenarios 31 and 32, in Codex and in Claude Code.
- Live Codex loading: whether an installed plugin's skills load whatever the session's directory, and Codex's install scopes (item 7 above).
- That a plugin enabled only in a child's project settings is absent from a session started in the home repository (item 7's inference; scenario 30).
- Each agent's approval prompt and sandbox refusal for `git -C <sibling>` and for a write in a sibling repository, with and without `--add-dir` (scenario 24).
- The id rules against Linear: another workspace, a deleted project, and a moved issue (scenarios 11 to 13 and item 8).
- The home block and the tracking block read late by an outside skill (scenarios 28 and 29).
- The submodule case on a detached commit, where the issue comes from the request alone.
