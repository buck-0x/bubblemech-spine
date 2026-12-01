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
