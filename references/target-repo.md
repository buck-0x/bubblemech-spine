# Target repository

Read at a skill's opening step, before its first path or command. The target is the repository a piece of tracked work belongs to, not the directory the session started in. A session that starts in one tracked repository and works only there resolves to that repository at every step below.

## Resolve the target

**For a change**, the target is the work tree the changed path is in: `git -C <directory> rev-parse --show-toplevel`, where `<directory>` is the path's nearest existing ancestor directory, so a file not created yet resolves like its future neighbors. A linked worktree resolves to its own root. A folder that is its own repository (a submodule, or a clone nested inside another repository) resolves to itself and is its own target.

**For a lifecycle event that changes no file** (Start work before the first edit, waiting for input, Resume, PR review, a release stage, the read-back after a merge), the target is the first of:

1. the repository of the path, branch, or PR the request names;
2. the target already used for that issue in this session;
3. the session's own repository, when it has a contract.

A session with none of the three asks which repository the issue is being worked in. It never picks one from the issue's project, a pointer file, or a similar directory name.

**A repository your human partner names** is taken by path, or by a name the session can resolve to exactly one path from its own instructions. A name that does not resolve that way is asked about, never matched by similarity.

**A repository without `docs/agents/issue-tracker.md` is untracked.** Tracking does not apply to work in it, and that says nothing about any other repository the session works in. One with a contract is an ordinary target, whether or not sessions start there.

**Two work trees are one repository** when `git rev-parse --path-format=absolute --git-common-dir`, run against each, prints the same directory. The plain form prints a relative `.git` in the main work tree, so its output cannot be compared as text; on a Git older than 2.31, resolve it against the work tree first. Read the contract and the folder files from the work tree the change lands in, once per work tree: a session that moves from a main checkout into a linked worktree of the same repository reads that worktree's copies there. An issue worked across work trees of one repository is not a spanning issue.

## Run against the target

Every repository-relative path and command in a skill or a contract means the target: `docs/agents/`, `AGENTS.md`, `.github/`, `.scratch/`, `docs/specs/`, `docs/plans/`, every `git` command, and every GitHub read or `gh` call that means "this repository". Skills and contracts keep their relative paths. Run them in a form that does not depend on the shell's directory:

- **Git:** `git -C <target root>` for every command.
- **Files:** an absolute path under the target root for every read and write.
- **`gh`:** `-R <owner>/<name>`, taken from the target's remote. `gh api` takes no `-R`: its path names the repository, `repos/<owner>/<name>/...`, with `--hostname <host>` for a GitHub Enterprise Server remote.
- **A tool that takes a working directory for each call** may set it to the target root instead, and then a command block runs as written.

A multi-line block is run with those forms applied to each command. Which remote a skill reads stays that skill's own rule. A commit or branch follows the target repository's own branch and worktree rules.

A `cd` is not one of the forms. Claude Code's shell keeps a `cd` only from a foreground command that succeeds and ends inside the session's working directories; otherwise it returns to the start folder, and a subagent never keeps one. A relative write after a `cd` that did not hold lands in the session's repository without an error.

**A target outside the session's directories** must be granted before work starts: `--add-dir` in either agent, or the agent's configuration. A refused or unapproved write is reported and never worked around. The `git -C` form may ask for approval where plain `git` does not, since an allow rule written for `git push` does not match `git -C <target root> push`.

## Check where writes land

1. Before a write, the path is absolute and under the target root.
2. After it, the file exists at that path.
3. Before a commit, every path the run wrote for that commit appears in `git -C <target root> diff --cached --name-only`; one that does not has landed somewhere else.

A failed check stops the commit and is reported. What else may be staged or uncommitted in the target stays each skill's own rule.

## Per session and per target

Targets are independent. Each target's contract supplies its own team, home project, folder projects, extra projects, GitHub integration value, promotion path, release settings, review policy, access restrictions, GraphQL copy, and spine. Nothing carries from one target to another, and trust-the-config holds per target.

- **Access is the session's.** MCP tools and the API key belong to the session. Which variable holds the key is the target's: the variable the contract names on its `API key variable` line, `LINEAR_API_KEY` when it names none, because a personal key belongs to one workspace.
- **Policy is the target's.** A target's explicit access restriction applies to work on that target only. GraphQL recipes come from the plugin's `references/graphql.md` for every target, as its opening paragraph, "Which copy to read", says.
- **The issue is identified per target:** from the request, the target's current branch, and plan linkage in the target. A work tree with no current branch (a submodule on a detached commit) offers the request and plan linkage only. The issue is checked against the team of the target its work belongs to, and its branch is cut in the target.
- **The local fallback is under the target:** `<target>/.scratch/<feature-slug>/issues/`, after confirming Git ignores the path there (`git check-ignore -q`). When Git does not ignore it, write the files anyway, stage nothing, and say so. The fallback is a write like any other and needs the same grant.
- **Each `SYNC-TODO:` line names the target and the absolute path.** When the target is a linked worktree, the report says the files go with it: `git worktree remove` deletes ignored files without a warning, so they are replayed or copied out before the worktree is removed.

## One issue in several repositories

An issue whose change lands in several repositories may span them when its team is each target's configured team and Linear can show every repository's PRs. With another team, the lifecycle skill's other-team question applies first. A status Action learns that another repository has a part only from a PR the GitHub integration attached to the issue, or from that repository's path record, so a target without the integration is invisible to the others. Before any tracker write on an issue that will span, read each target's contract:

- **Every target reads `GitHub integration installed: true`:** span. Name any target without the status Action: it writes no path record, so the other targets' Actions hold the issue with `spans repositories: <ID> (no record from <repository>)` after its PR merges, until a person sets the status.
- **Any target reads `false`:** say so and ask. The recommended answer is one issue per repository, with a `blocks` relation between them when the order matters. If your human partner chooses to span anyway, the report names the targets whose merges the others cannot see.

Each target's PR carries the magic words its own contract prescribes. There is one completion summary, revised to list each repository's commits and to say which have not merged yet.

Under a cross-repository parent a ticket never spans repositories: work that changes two repositories is one ticket per repository, joined by `blocks` when the order matters, each carrying its `Lands in:` line (`references/cross-repo.md`). At Start work, an issue with no line whose parent's `Spec:` permalink names a repository other than the target stops the claim, and the question names three readings: the lead's ticket, which with no line lands in the lead; this repository's ticket lacking its line; or the lead's ticket worked from this repository, which spans by the rules above. The third is offered only where the parent is not cross-repository. With nobody to answer, a session under a cross-repository parent leaves the issue, claims nothing, and names it in its report; under a parent that is not cross-repository it works the issue by today's rules and names the parent and its lead in its report.

## Ids Linear does not return

One session is signed in to one workspace, and two workspaces can each have a team with the same key. Three rules, none of them a lookup of the contract's values:

- **Compare ids.** An issue belongs to the target's team when its team *id* equals the contract's. A key comparison passes in the wrong workspace.
- **Pass ids.** Every create, and every team-scoped or project-scoped read, passes the contract's ids, never a key or a name, so a write in the wrong workspace fails instead of landing on a namesake team. The key stays for text: matching identifiers in branch names, files, and PR text, and display.
- **A mismatch stops writes and names both readings.** The contract and the session disagree about Linear when the identifier Linear returns for an issue carries the contract's team key but its team id differs, or when Linear does not return the contract's team or project id. The session cannot tell why without a probe: another workspace, a deleted project, a team its access cannot read, or a stale id. Make no Linear write for that target, use the local fallback, name the target and the id Linear did not return, and give both next steps: if this target uses another workspace, sign in there; otherwise run `validate-linear-settings` for it, and `migrate-linear-tracking` if the audit fails.

The comparison uses the identifier Linear returns, not the one the request or the branch named. An issue moved to another team is expected to resolve by its old identifier and come back under its new key; that is the other-team case, which the lifecycle skill asks about. A mismatch is not that case, so it does not ask which issue applies.

One exception concerns a member's ticket under the lead's parent. When `to-tickets` creates a ticket that lands in another repository and Linear does not return that repository's team or project id, the rule still governs that repository as a target: no Linear write there, and both next steps in the report. No local fallback file is written for it: a file in that repository's `.scratch/` holds no parent, so the parent could move, and the spec retire, without that part. The ticket is created in the lead instead, under the parent, with its line in the form `Lands in: https://<host>/<owner>/<name> (awaiting placement)` (`references/cross-repo.md`, "Creating a ticket for a member").

## Each skill's opening step

A skill that writes works on one target per run. `orient-spine`'s sweep reads several targets in one run and writes to none (`skills/orient-spine/SKILL.md`, "Sweep"). The target is the first of:

1. the repository your human partner names, resolved as under "Resolve the target";
2. the repository whose contract or lifecycle step started the run: a contract's Spine section that sends a session to `orient-spine` or `amend-spine`, or a lifecycle step that suggests `validate-linear-settings`, means that contract's repository;
3. the session's repository.

Each skill then opens as follows:

- `linear-tracking` resolves the target for each change and each event, and names the target root when it hands off to another skill.
- `setup-linear-tracking` names the target root and its remote and gets a yes before it provisions anything.
- `migrate-linear-tracking` names the target root and its remote at the top of its manifest.
- `orient-spine`, with no target from the first two sources and neither `docs/agents/spine.md` nor a contract in the session's repository, says so and asks whether another repository was meant, offering two answers: name one repository, or sweep. When the session's repository carries the home block (the `linear-tracking-home` markers) and nobody is there to answer, it sweeps, since the run writes nothing. With a contract and no spine it stops with its usual message.
- `validate-linear-settings`, with no target from the first two sources and no contract in the session's repository, asks whether another repository was meant before it reports `N/A`; a no gives its usual report.
- `setup-spine` and `amend-spine` ask the same question when the session's repository has no contract.
- `coordinate-sessions` works one target per run, reads that target's contract, and stops with its one line when the contract has no `## Coordination` section.

Every skill that writes works on one target per run; `orient-spine`'s sweep reads several and writes to none.
