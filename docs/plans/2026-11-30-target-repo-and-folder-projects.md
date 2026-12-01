# Target repository resolution and folder projects. Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Make every skill, reference, and template work against the repository a change belongs to instead of the session's working directory, and let one folder of a repository create its work in a second Linear project of the same team, per the approved spec.

**Architecture:**
- **The script.** `templates/status_action.py` learns the shared line, reads the tracked folder files through its `Git` object during collection, lists every project of the repository, finds this repository's to-spec parents by permalink across the team, tells a missing project from an outage, and applies the shared-project rules. `main`, `run`'s signature, `Issue`, and `templates/status-action.yml` do not change.
- **Two references carry the rules once.** `references/target-repo.md` (resolving the target, command forms, the landing check, the id rules, the span check, each skill's opening step) and `references/folder-projects.md` (the folder file, which copy applies, routing, the shared line). Skills gain one opening step that cites them and keep their relative paths.
- **The contract restates what outside skills need.** `to-spec`, `to-tickets`, `triage`, and `wayfinder` read only the installed contract, so the contract template carries the target sentence and the routing paragraph in full.
- **Phrase tests pin the text.** Two new files, `tests/test_target_repo_contract.py` and `tests/test_folder_project_contract.py`, in the style of `tests/test_promotion_path_contract.py`.

**Tech Stack:** Python 3.10+ standard library (`unittest`, `dataclasses`, `subprocess`, `re`, `json`); git; Linear GraphQL; Markdown.

**Spec:** `docs/specs/2026-11-28-target-repo-and-folder-projects-design.md` (approved 2026-11-30). "Decision N" below is that spec's numbering.

**Out of this plan:**
- cross-repository parents and a home-repository orientation sweep (the second spec, not written);
- any contract, project, or spine for a home repository;
- updating installed contracts or installed Action scripts (`migrate-linear-tracking` is the path);
- closing the unmerged branch `brad/monorepo-subprojects` (your human partner's call).

## Global Constraints

- **No skill is added or renamed.** Both plugin manifests keep their skill lists and counts.
- **Folder file** (exact):
  - name `linear-project.md`, at the root of the folder, tracked by Git;
  - heading `# Linear project for this folder`;
  - lines ``- Project: `<name>` (id `<id>`)`` and ``- Shared with other repositories: `yes` `` or `` `no` ``;
  - placeholders `{{FOLDER_PROJECT_NAME}}`, `{{FOLDER_PROJECT_ID}}`, `{{FOLDER_PROJECT_SHARED}}`, named in `references/folder-projects.md` and nowhere in setup's step 6 or the migrate skill.
- **Contract placeholder:** `{{PROJECT_SHARED}}`, rendered `yes` or `no`, named in the template, in setup's step 6, and in the migrate skill.
- **Home block markers:** `<!-- linear-tracking-home:begin -->` and `<!-- linear-tracking-home:end -->`.
- **Commands** (exact, wherever a file states them):
  - `git -C <directory> rev-parse --show-toplevel`
  - `git rev-parse --path-format=absolute --git-common-dir`
  - `git -C <target root> diff --cached --name-only`
  - `git check-ignore -q`
  - `git ls-files ':(glob)**/linear-project.md'`
  - `git diff --name-status <remote>/<entry branch> -- ':(glob)**/linear-project.md'`
- **Strings from the spec** (exact):
  - Action failures: `folder project ignored: <path> (<reason>)` with `<reason>` one of `at the repository root`, `nested under <path>`, `no project line`, `placeholder values`; `folder project not found: <path>`; `run stopped: home project not found`
  - orientation: `claimed, no branch here`, `folder project not on entry branch: <path>`, `folder project missing here: <path>`
  - `SYNC-TODO: confirm project for <ID>`
  - fallback file line `Project: <name> (id <id>)`
  - back-link `Project spine (<owner>/<name>): <link>`
  - audit rows `Folder projects / local`, `Folder projects / entry branch`, `Folder projects / team`, `Folder projects / contract text`, `Shared line / local`, `Shared line / project`
- **Plan-chosen, since the spec names none:**
  - the routing paragraph in the contract opens with the bold lead `**Which project a new item goes to.**`; the audit's `Folder projects / contract text` row and the lifecycle skill's half-installed check look for that lead;
  - `SYNC-TODO: folder project text not installed`, reported when migration's folder-project edit set is declined and by the lifecycle skill when it reads a folder file under a contract without the lead;
  - `SYNC-TODO: target repository text not installed`, reported when migration's target-repository edit set is declined;
  - in `nested under <path>`, `<path>` is the outer file's path (`ui/linear-project.md`);
  - a folder file at the repository root is invalid and is not an outer folder for the nesting rule; nesting is judged against any other file that carries the heading, usable or not;
  - one `folder project not found` line per folder file whose project Linear does not return;
  - script names: `Contract.project_shared`, `FolderProject`, `folder_projects`, `FOLDER_PATHSPEC`, `Git.tracked`, `Git.read`, `ProjectNotFound`, `LinearClient.spec_parents`.
- **Packages:** bump `0.9.0` to `0.10.0` in `.claude-plugin/plugin.json`, `.codex-plugin/plugin.json`, and both version fields of `.claude-plugin/marketplace.json` (Task 19). `.agents/plugins/marketplace.json` carries no version.
- **Prose:**
  - no em dashes or en dashes in new text; the existing UNVERIFIED literal in `references/settings-validation.md` stays as it is;
  - "your human partner", never "the user";
  - "this repository's projects" means the home project plus every folder project;
  - earlier specs and plans are not rewritten; Task 18 adds Status annotations only.
- **Script:** standard library only; one file; with no folder file and no shared line every existing result is unchanged except that a to-spec parent outside the home project is now followed.
- **Test command:** `python3 -m unittest discover -s tests`. Script tests import the module with `sys.path.insert(0, str(ROOT / "templates")); import status_action as sa`.
- **Where this runs:** the worktree `.claude/worktrees/home-repo-target-resolution`, branch `brad/home-repo-target-resolution`. Behavior checks use scratch repositories and a scratch Linear project, never this repository's own tracking.

## Review Focus

1. **A to-spec parent is found by permalink, never by project.** The contract definition, the lookup recipe, the lifecycle guard, and the Action's gates must all say "on the configured team". One surface left on "in the configured project" publishes a second parent. Tasks 4 to 6 and 10 to 12 pin this.
2. **Not found is not an outage.** A folder project Linear does not return is a failure line and the run goes on; the home project not returned stops the run with its own line; an outage and a failed tracked-files read stop it as today. Tasks 4 and 5 pin this.
3. **The shared rule never prints for another repository's work.** An untied approved parent in a shared project is neither followed nor reported, and no claim is tied by its assignee. Tasks 6 and 13 pin this.
4. **Placeholder sets.** `{{PROJECT_SHARED}}` joins the template, setup's step 6, and the migrate skill in one commit, or `tests/test_completion_scope_contract.py::test_placeholders` fails. The three folder placeholders stay out of both skills. Tasks 8 and 10 pin this.
5. **No `cd`.** `references/target-repo.md` names `git -C`, absolute paths, and `gh -R`, with `gh api` taking the repository in its path. No file added or edited by this plan tells a session to `cd` into a target. Task 7 pins this.
6. **Half-installed sets.** Migration never writes a folder file without the folder-project edit set, and the `Also works issues from` edit carries the line alone. Task 17 pins this.

---

**Before Task 1:** the approved spec is already committed (`391bc2c`). Start from a clean tree and confirm `python3 -m unittest discover -s tests` passes before any edit.

### Task 1: Settle the spec's "Open before building" items

**Files:**
- Create: `tests/target-repo-validation.md`, `tests/folder-project-validation.md` (each with a first section `## Open before building`; Task 19 completes them)

**Interfaces:**
- Produces: one answer per item, which Tasks 4, 5, 6, 7, 11, 12, and 15 read.

- [ ] **Step 1: Answer each item and record the evidence (schema excerpt, command output, or documentation link with the date read).**

  In `tests/folder-project-validation.md`:
  1. An issue filter can combine `team: { id: { eq } }`, `state: { type: { nin: ["completed", "canceled"] } }`, and `description: { containsIgnoreCase }`; note what the listing costs on a large team.
  2. How Linear answers `project(id:)` for a deleted project and for an id from another workspace: null, or an `Entity not found` error.
  3. Whether a project-scoped issue query takes several project ids in one filter (`project: { id: { in: [...] } }`) or must run once per project.
  4. What the Linear MCP's issue calls return among: description, the parent's description, attachments, the team id.

  In `tests/target-repo-validation.md`:
  5. How Codex and Claude Code give a command a working directory, and whether it persists between calls.
  6. How each agent loads a nested or out-of-tree `AGENTS.md`, and how the mattpocock skills locate the contract.
  7. How each agent's permission and sandbox rules treat `git -C <path>` and writes outside the directory the session started in, and which plugin install scopes reach a home session.
  8. That an issue moved to another team resolves by its old identifier and comes back under its new one.
  9. That `git worktree remove` discards ignored files.

- [ ] **Step 2: Apply the fallback when item 1 fails.** The spec names it: the Action uses the union of project listings with no permalink listing, and the audit gains a row for this repository's to-spec parents that sit outside its projects. In that case drop `spec_parents` from Tasks 4 and 5, add the row in Task 15, and record the change under a new `## Deviations` section at the end of the spec.

- [ ] **Step 3: Mark anything that needs a live workspace or the other agent as `unverified`, with the exact check still to run.** Do not guess an answer.

- [ ] **Step 4: Commit**

```bash
git add tests/target-repo-validation.md tests/folder-project-validation.md
git commit -m "docs(tests): record open-before-building answers for target repo and folder projects"
```

### Task 2: The shared line in the parsed contract

**Files:**
- Modify: `templates/status_action.py` (`Contract`, `parse_contract`)
- Test: `tests/test_status_action_parse.py`

**Interfaces:**
- Produces: `Contract.project_shared: bool = False`, the last field of the dataclass, so every existing `Contract(...)` call stays valid.

- [ ] **Step 1: Write the failing tests** (add `import dataclasses` to the file)

```python
class SharedLineTest(unittest.TestCase):
    LINE = "- Shared with other repositories:"

    def shared(self, line):
        kept = [l for l in contract_text(None).splitlines() if not l.startswith(self.LINE)]
        if line is not None:
            kept.insert(next(i for i, l in enumerate(kept) if l.startswith("- Project:")) + 1, line)
        return sa.parse_contract("\n".join(kept) + "\n", "main").project_shared

    def test_yes_in_any_case_with_or_without_backticks_is_shared(self):
        for value in ("`yes`", "yes", "`YES`", "Yes"):
            self.assertTrue(self.shared(f"{self.LINE} {value}"), value)

    def test_anything_else_is_not_shared(self):
        for line in (None, f"{self.LINE} `no`", f"{self.LINE} `{{{{PROJECT_SHARED}}}}`",
                     f"{self.LINE} `sometimes`", self.LINE):
            self.assertFalse(self.shared(line), line)

    def test_field_is_last_and_defaults_to_false(self):
        field = dataclasses.fields(sa.Contract)[-1]
        self.assertEqual((field.name, field.default), ("project_shared", False))
```

- [ ] **Step 2: Run to verify failure:** `python3 -m unittest tests.test_status_action_parse -v`. Expected: `AttributeError: 'Contract' object has no attribute 'project_shared'`.

- [ ] **Step 3: Implement.** Add `project_shared: bool = False` after `secret_store`. In `parse_contract`, read `issues.get("Shared with other repositories", "")` through `_plain`, lowercased, and pass `project_shared=value == "yes"`. Never raise for this line: an absent line, an unexpanded placeholder, and any other value all read as not shared.

- [ ] **Step 4: Run to verify pass:** the same command, then the whole suite.

- [ ] **Step 5: Commit**

```bash
git add templates/status_action.py tests/test_status_action_parse.py
git commit -m "feat(status-action): read the shared line from the contract"
```

### Task 3: Folder files in the script

**Files:**
- Modify: `templates/status_action.py` (new section after "Contract parsing"; `Git`)
- Create: `tests/test_status_action_folders.py`
- Test: `tests/test_status_action_git.py`

**Interfaces:**
- Produces:
  - `FOLDER_PATHSPEC = ":(glob)**/linear-project.md"` and `FOLDER_HEADING = "# Linear project for this folder"`;
  - `FolderProject(path: str, project_id: str, shared: bool)`, frozen;
  - `folder_projects(files: Mapping[str, str]) -> tuple[list[FolderProject], list[str]]`, pure: `files` maps each tracked path (POSIX separators, from the repository root) to its text; it returns the usable files and the failure lines, each in path order;
  - `Git.tracked(pathspec: str) -> list[str]` and `Git.read(path: str) -> str`.

- [ ] **Step 1: Write the failing tests** in `tests/test_status_action_folders.py` (same header and import as the other script tests)

```python
VALID = ("# Linear project for this folder\n\nText.\n\n- Project: `Design System` (id `proj-ds`)\n"
         "- Shared with other repositories: `no`\n")


def folder(project="proj-ds", shared="`no`", name="Design System"):
    return VALID.replace("proj-ds", project).replace("`no`", shared).replace("Design System", name)


class FolderProjectsTest(unittest.TestCase):
    def test_usable_files_in_path_order(self):
        found, lines = sa.folder_projects({"ui/linear-project.md": folder(),
                                           "apps/web/linear-project.md": folder("proj-web", "`yes`")})
        self.assertEqual(found, [sa.FolderProject("apps/web/linear-project.md", "proj-web", True),
                                 sa.FolderProject("ui/linear-project.md", "proj-ds", False)])
        self.assertEqual(lines, [])

    def test_a_file_without_the_heading_is_somebody_elses(self):
        self.assertEqual(sa.folder_projects({"docs/vendor/linear-project.md": "# Notes\n\n- Project: x\n"}), ([], []))

    def test_each_unusable_file_gives_its_failure_line(self):
        found, lines = sa.folder_projects({
            "linear-project.md": folder(),
            "ui/linear-project.md": folder(),
            "ui/kit/linear-project.md": folder("proj-kit"),
            "api/linear-project.md": "# Linear project for this folder\n\nNo list here.\n",
            "web/linear-project.md": folder("{{FOLDER_PROJECT_ID}}", name="{{FOLDER_PROJECT_NAME}}"),
        })
        self.assertEqual([f.path for f in found], ["ui/linear-project.md"])
        self.assertEqual(lines, [
            "folder project ignored: api/linear-project.md (no project line)",
            "folder project ignored: linear-project.md (at the repository root)",
            "folder project ignored: ui/kit/linear-project.md (nested under ui/linear-project.md)",
            "folder project ignored: web/linear-project.md (placeholder values)",
        ])

    def test_nesting_is_judged_against_an_unusable_outer_file_too(self):
        _, lines = sa.folder_projects({"ui/linear-project.md": "# Linear project for this folder\n",
                                       "ui/kit/linear-project.md": folder("proj-kit")})
        self.assertEqual(lines, ["folder project ignored: ui/kit/linear-project.md (nested under ui/linear-project.md)",
                                 "folder project ignored: ui/linear-project.md (no project line)"])

    def test_a_sibling_with_a_shared_prefix_is_not_nested(self):
        found, lines = sa.folder_projects({"ui/linear-project.md": folder(),
                                           "ui-kit/linear-project.md": folder("proj-kit")})
        self.assertEqual((len(found), lines), (2, []))

    def test_shared_reads_like_the_contract_line(self):
        for value, expected in (("`yes`", True), ("YES", True), ("`no`", False), ("`maybe`", False)):
            found, _ = sa.folder_projects({"ui/linear-project.md": folder(shared=value)})
            self.assertEqual(found[0].shared, expected, value)
        found, _ = sa.folder_projects({"ui/linear-project.md": VALID.split("- Shared")[0]})
        self.assertFalse(found[0].shared)

    def test_a_failure_line_never_quotes_the_file(self):
        _, lines = sa.folder_projects({"ui/linear-project.md": "# Linear project for this folder\n\nsecret words\n"})
        self.assertNotIn("secret", lines[0])
```

  And in `tests/test_status_action_git.py`, class `GitTests`:

```python
    def test_tracked_lists_committed_and_staged_files_and_not_untracked_ones(self):
        work = self.repo.work
        for path in ("linear-project.md", "ui/linear-project.md", "ui/kit/linear-project.md", "docs/other.md"):
            (work / path).parent.mkdir(parents=True, exist_ok=True)
            (work / path).write_text("x\n")
        self.repo.git("add", "linear-project.md", "ui/linear-project.md")
        self.repo.git("commit", "-q", "-m", "folder files")
        self.repo.git("add", "ui/kit/linear-project.md")
        (work / "api").mkdir()
        (work / "api/linear-project.md").write_text("untracked\n")
        self.assertEqual(sa.Git(work).tracked(sa.FOLDER_PATHSPEC),
                         ["linear-project.md", "ui/kit/linear-project.md", "ui/linear-project.md"])

    def test_tracked_is_empty_without_a_match(self):
        self.assertEqual(sa.Git(self.repo.work).tracked(sa.FOLDER_PATHSPEC), [])

    def test_tracked_outside_a_repository_is_an_error(self):
        with self.assertRaises(sa.GitHistoryError):
            sa.Git(self.repo.root).tracked(sa.FOLDER_PATHSPEC)

    def test_read_returns_the_work_tree_text_and_fails_as_a_git_error(self):
        (self.repo.work / "note.md").write_text("hello\n")
        git = sa.Git(self.repo.work)
        self.assertEqual(git.read("note.md"), "hello\n")
        with self.assertRaises(sa.GitHistoryError):
            git.read("missing.md")
```

- [ ] **Step 2: Run to verify failure:** `python3 -m unittest tests.test_status_action_folders tests.test_status_action_git -v`. Expected: `AttributeError: module 'status_action' has no attribute 'folder_projects'` (and `FOLDER_PATHSPEC`).

- [ ] **Step 3: Implement.**
  - `Git.tracked`: `self._output("ls-files", "-z", "--", pathspec)`, split on NUL, empty entries dropped, sorted.
  - `Git.read`: the text of `self.cwd / path` as UTF-8 with `errors="replace"`; an `OSError` becomes `GitHistoryError(f"cannot read {path}")`.
  - `folder_projects`: keep the files that open with `FOLDER_HEADING` (their first non-blank line, as the spec's decision 13 says "opening with the heading"; a file that only quotes the heading further down is somebody else's); then, per file in path order, the first reason that applies, in this order: `at the repository root` (no `/` in the path), `nested under <outer path>` (the nearest other kept file, not at the root, whose folder is a proper path prefix on a `/` boundary), `no project line` (the `- Project:` bullet does not match the contract's ``- Project: `<name>` (id `<id>`)`` form; reuse `_bullets` and the pattern in `_id_pair` without its error message), `placeholder values` (the name or the id contains `{{`). The shared value is read exactly as Task 2 reads the contract's.

- [ ] **Step 4: Run to verify pass:** the same command, then the whole suite.

- [ ] **Step 5: Commit**

```bash
git add templates/status_action.py tests/test_status_action_folders.py tests/test_status_action_git.py
git commit -m "feat(status-action): parse folder project files and list tracked files"
```

### Task 4: Linear client: a missing project and the spec-parent listing

**Files:**
- Modify: `templates/status_action.py` (`LinearClient.project_issues`, new `ProjectNotFound`, new `LinearClient.spec_parents`)
- Test: `tests/test_status_action_linear.py`

**Interfaces:**
- Consumes: Task 1 items 1 and 2.
- Produces:
  - `class ProjectNotFound(LinearUnavailable)`, raised by `project_issues` when Linear answers `project: null`, rejects with kind `not_found`, or returns a project whose `trashed` is true (Task 1 item 2: a deleted project stays in the trash for 30 days and may still be returned);
  - `LinearClient.spec_parents(team_id: str, repository: str) -> list[Issue]`: every open issue on the team whose description contains `Spec: https://github.com/<repository>/blob/` without regard to case. The prefix is the one `_SPEC_PERMALINK_LINE` matches; callers still apply `is_to_spec_parent`.

- [ ] **Step 1: Write the failing tests** in class `ReadTests`

```python
    def test_project_issues_tells_a_missing_project_from_an_outage(self):
        for reply in (data({"project": None}), {"errors": [{"message": "Entity not found: Project"}]},
                      data({"project": {"trashed": True, "issues": page([issue_node("ENG-1")])}})):
            linear, _ = client(reply)
            with self.assertRaises(sa.ProjectNotFound):
                linear.project_issues("gone")
        linear, _ = client({"errors": [{"message": "Internal server error"}]})
        with self.assertRaises(sa.LinearUnavailable) as caught:
            linear.project_issues("proj")
        self.assertNotIsInstance(caught.exception, sa.ProjectNotFound)

    def test_project_not_found_is_still_a_linear_failure(self):
        self.assertTrue(issubclass(sa.ProjectNotFound, sa.LinearUnavailable))

    def test_spec_parents_filters_by_team_id_open_state_and_permalink_prefix(self):
        linear, opener = client(data({"issues": page([issue_node("ENG-1")], "p1")}),
                                data({"issues": page([issue_node("ENG-2")])}))
        self.assertEqual([i.identifier for i in linear.spec_parents("team-1", "Org/A")], ["ENG-1", "ENG-2"])
        body = opener.body(1)
        for fragment in ("containsIgnoreCase", "nin", "team"):
            self.assertIn(fragment, body["query"])
        self.assertEqual(body["variables"]["team"], "team-1")
        self.assertEqual(body["variables"]["needle"], "Spec: https://github.com/Org/A/blob/")
        self.assertEqual(opener.body(2)["variables"]["after"], "p1")
```

- [ ] **Step 2: Run to verify failure:** `python3 -m unittest tests.test_status_action_linear -v`. Expected: `AttributeError: module 'status_action' has no attribute 'ProjectNotFound'`.

- [ ] **Step 3: Implement.** In `project_issues`, add `trashed` to the project's selection, and catch `_Rejected` with kind `not_found`, a null `project` on any page, and a project whose `trashed` is true, raising `ProjectNotFound("Linear returned no such project")`; every other failure propagates unchanged. A reply without `trashed`, or with it null or false, is a live project, so the existing fixtures need no change. `spec_parents` follows `issues_in_states`: one paged `issues` query with `$team: ID!`, `$needle: String!`, `$after: String`, the filter `{ team: { id: { eq: $team } }, state: { type: { nin: ["completed", "canceled"] } }, description: { containsIgnoreCase: $needle } }`, the `IssueFields` fragment, and `@_reply_shape`.

- [ ] **Step 4: Run to verify pass:** the same command, then the whole suite. `test_project_issues_paginates` must still pass.

- [ ] **Step 5: Commit**

```bash
git add templates/status_action.py tests/test_status_action_linear.py
git commit -m "feat(status-action): tell a missing project from an outage and list spec parents by permalink"
```

### Task 5: The sweep reads every project of the repository

**Files:**
- Modify: `templates/status_action.py` (`_STOPPED`, `_Sweep.__init__`, `_Sweep.collect` and its docstring, `_plan`, `_capped`)
- Test: `tests/test_status_action_run.py`

**Interfaces:**
- Consumes: `Contract.project_shared`, `folder_projects`, `Git.tracked`, `Git.read`, `ProjectNotFound`, `LinearClient.spec_parents`.
- Produces, on `_Sweep`:
  - `_project`: the identifiers in the union of the listings;
  - `_shared`: the identifiers listed from a project marked shared (the home project when `contract.project_shared`, a folder project when any file for its id says `yes`);
  - `_recorded`: the identifiers carrying this repository's path record;
  - `_member(issue) -> bool`: `issue.identifier in self._project or is_to_spec_parent(issue, self.repository)`, used wherever `_plan` and `_capped` test `in self._project` today.

- [ ] **Step 1: Extend the fakes.**
  - `FakeLinear.__init__` gains `folder_projects=None` (a dict of project id to identifiers) and `missing=()`; `self.project` stays the home project `proj-1`'s list. `project_issues(project_id)` returns the home list for `proj-1` (keeping the `edits` hook there) and a folder list for a known id; an id in `missing`, or unknown, raises `sa.ProjectNotFound`; an id in a new `outage` set raises `sa.LinearUnavailable`.
  - `FakeLinear.spec_parents(team_id, repository)` records the call and returns the held open issues on the team whose description contains `f"Spec: https://github.com/{repository}/blob/"` without regard to case.
  - `Repo.folder_file(path, text)` writes the file under `self.work` and stages it with `git add -- <path>`; call it after the history is built, right before the sweep.
  - `NoGit` gains `def tracked(self, pathspec): return []`; every other attribute still raises.

- [ ] **Step 2: Write the failing tests** (new class `FolderProjectRunTests(RunTestCase)`; each builds its history with `Repo.feature` and `Repo.promote` as the neighboring tests do)

```python
DS = ("# Linear project for this folder\n\n- Project: `Design System` (id `proj-ds`)\n"
      "- Shared with other repositories: `no`\n")
```

  | Test | Arrangement | Expected |
  |---|---|---|
  | `test_no_folder_file_lists_only_the_home_project` | no folder file | the `project_issues` calls are exactly `[("project_issues", "proj-1")]` |
  | `test_approved_parent_in_a_folder_project_is_followed` | `test_parent_outside_the_configured_project_is_not_followed`'s arrangement, plus `ui/linear-project.md` and `folder_projects={"proj-ds": ["ENG-30", "ENG-31"]}` | `ENG-30` is among the changes; no failures |
  | `test_a_project_named_by_two_folders_is_listed_once` | `ui/` and `apps/web/` both name `proj-ds` | one `("project_issues", "proj-ds")` call |
  | `test_a_folder_file_naming_the_home_project_is_redundant` | `ui/linear-project.md` names `proj-1` | one `("project_issues", "proj-1")` call; no failures |
  | `test_unusable_folder_file_fails_the_run_and_other_issues_move` | `ui/linear-project.md` with `{{FOLDER_PROJECT_ID}}`; `test_simple_merge`-style issue | the issue's change is applied; failures are `["folder project ignored: ui/linear-project.md (placeholder values)"]` |
  | `test_folder_project_linear_does_not_return` | valid file, `missing={"proj-ds"}` | the other issue's change is applied; failures are `["folder project not found: ui/linear-project.md"]` |
  | `test_home_project_not_returned_stops_the_run` | `missing={"proj-1"}` | no changes; failures are `["run stopped: home project not found"]` |
  | `test_an_outage_on_a_folder_listing_stops_the_run` | valid file, `outage={"proj-ds"}` | failures are `["run stopped: Linear unavailable"]` |
  | `test_a_failed_tracked_files_read_stops_the_run` | a `sa.Git` subclass whose `tracked` raises `sa.GitHistoryError("x")` | failures are `["run stopped: git history unavailable"]` |
  | `test_to_spec_parent_outside_every_listed_project_is_followed` | `parent("ENG-30", "In Review", ["ENG-31"])`, `ENG-31` merged into `staging` by a PR here, `project=["ENG-31"]` | `ENG-30` is among the changes |

- [ ] **Step 3: Run to verify failure:** `python3 -m unittest tests.test_status_action_run -v`. Expected: the new tests fail (`run stopped: Linear unavailable` where a line is expected, missing changes); every existing test still passes with the extended fakes.

- [ ] **Step 4: Implement.**
  - `_STOPPED`: add `(ProjectNotFound, "home project not found")` before the `LinearUnavailable` entry, since the first matching kind wins.
  - `collect`, after the fetch and the path-record listing: list the home project (a `ProjectNotFound` here propagates and stops the run); read `self.git.tracked(FOLDER_PATHSPEC)` and each file with `self.git.read`; pass them to `folder_projects`; `self.fail` each returned line with no identifier; list each folder project id not listed yet, in path order, recording `folder project not found: <path>` for a `ProjectNotFound` and going on; list `self.linear.spec_parents(team, self.repository)`.
  - Build `project` as the union of the listings by identifier, and use it where the single listing is used now: `_known`, the foreign-spec loop, and the Ready for Dev candidates. `scope` takes `is_to_spec_parent` issues from the union and from the permalink listing.
  - Replace `identifier in self._project` in `_plan` (`in_project`) and `issue.identifier in self._project` in `_capped` with `self._member(issue)`.
  - Update `collect`'s docstring to name the reads in their new order.

- [ ] **Step 5: Run to verify pass:** the whole suite. An existing test that now fails must be one asserting that a to-spec parent of `org/a` outside the home project is not followed; invert only such a test and name it in the commit body. Any other failure is a regression to fix in the script.

- [ ] **Step 6: Commit**

```bash
git add templates/status_action.py tests/test_status_action_run.py
git commit -m "feat(status-action): sweep every project of the repository and follow spec parents by permalink"
```

### Task 6: Shared-project rules in the Action

**Files:**
- Modify: `templates/status_action.py` (`_approved_parent` and its docstring, new `_Sweep._tied`, `_report_foreign_spec` and its docstring, the docstring of `is_to_spec_parent`)
- Test: `tests/test_status_action_run.py`, `tests/test_status_action_workflow.py`

**Interfaces:**
- Consumes: `_shared`, `_recorded`, `_member` from Task 5.
- Produces: `_Sweep._tied(issue, linked) -> bool`, memoized per identifier because `_approved_parent` is asked before and after `_capped`. It is true when any of these holds:
  1. a PR of this repository, open or merged, that Linear attaches to the parent and that is a sub-issue's PR (`_sub_issue_pr`);
  2. an open or merged evidence PR of this repository, in the run's listing, for one of the parent's implementation-scope sub-issues (`_merged_by_id`, `_open_by_id`);
  3. the parent or one of its sub-issues is in `_recorded`.

- [ ] **Step 1: Write the failing tests** (new class `SharedProjectRunTests(RunTestCase)`; `SHARED = dataclasses.replace(THREE_ROWS, project_shared=True)`). The parent in each row is a human-written one at `In Staging`, as in `test_approved_parent_moved_back_through_needs_human_is_held`.

  | Test | Arrangement | Expected |
  |---|---|---|
  | `test_untied_approved_parent_in_a_shared_project_is_neither_followed_nor_reported` | sub-issue at `In Main` by its Linear status, no PR here, no record | `sa.RunResult([], [], [])` |
  | `test_the_same_parent_in_an_unshared_project_is_followed` | the same arrangement with `THREE_ROWS` | the parent moves to `In Main` (pins that only the shared line changes the result) |
  | `test_approved_parent_tied_by_a_sub_issue_pr_in_the_listing` | the sub-issue merged and promoted through PRs here | the parent is among the changes |
  | `test_approved_parent_tied_by_a_part_of_pr_attached_to_it` | a PR here titled `Part of ENG-30`, attached to the parent, outside the listing (`FakeGitHub(elsewhere=...)`) | the parent is followed |
  | `test_approved_parent_tied_by_this_repositorys_path_record` | `record(REPO, ...)` attached to the sub-issue | the parent is followed |
  | `test_to_spec_parent_in_a_shared_project_is_followed_without_a_tie` | `parent(...)` whose sub-issue is at `In Main` by status only | the parent is followed |
  | `test_foreign_spec_line_in_a_shared_project_needs_a_merge_here` | `test_foreign_spec_report_reads_a_sub_issue_outside_the_project`'s arrangement under `SHARED` | no report |
  | `test_foreign_spec_line_in_a_shared_project_after_a_merge_here` | the same parent with a sub-issue merged by a PR here | `["spec in another repository: ENG-40"]` |
  | `test_ready_for_dev_is_unchanged_in_a_shared_project` | an existing Ready for Dev test's arrangement, run under `SHARED` and under `THREE_ROWS` | equal results |

  In `tests/test_status_action_workflow.py`: `test_render_workflow_never_reads_a_folder_file` in `RenderCommandTests`, which runs `--render-workflow` through that class's helper with `sa.Git` patched to raise on construction and asserts the output equals the render without the patch.

- [ ] **Step 2: Run to verify failure:** `python3 -m unittest tests.test_status_action_run tests.test_status_action_workflow -v`. Expected: the first, seventh, and eighth rows fail; the rest pass already and stay as guards.

- [ ] **Step 3: Implement.**
  - `_approved_parent`: after its existing checks, `if issue.identifier in self._shared and not self._tied(issue, linked): return False`. `_plan` already prints nothing for a parent that is not approved and has no PR of its own here, so the untied parent gets no line.
  - `_report_foreign_spec`: in a shared project, return unless a sub-issue merged through a PR here (`merged_here`).
  - Docstrings: `_approved_parent` and `_report_foreign_spec` state the shared rule and its limit (sub-issues whose PRs here all merged before the listing's start, with nothing attached and no record, do not tie the parent); `is_to_spec_parent` ends "The caller keeps to issues on the configured team; the project does not matter."
  - Ready for Dev and `_dependencies` are not touched.

- [ ] **Step 4: Run to verify pass:** the whole suite.

- [ ] **Step 5: Commit**

```bash
git add templates/status_action.py tests/test_status_action_run.py tests/test_status_action_workflow.py
git commit -m "feat(status-action): narrow approved parents and the foreign-spec line in shared projects"
```

### Task 7: The target-repository reference and the two pointers

**Files:**
- Create: `references/target-repo.md`, `templates/home-block.agents.md`, `tests/test_target_repo_contract.py`
- Modify: `templates/tracking-block.agents.md`, `references/install-tracking-pointer.md`

**Interfaces:**
- Consumes: Task 1 items 5 to 9.
- Produces: the section headings Tasks 12 to 17 cite: `## Resolve the target`, `## Run against the target`, `## Check where writes land`, `## Per session and per target`, `## One issue in several repositories`, `## Ids Linear does not return`, `## Each skill's opening step`.

- [ ] **Step 1: Write the failing tests.** Copy `read` and `section` from `tests/test_completion_scope_contract.py`.

```python
DASHES = (chr(0x2014), chr(0x2013))


class ReferenceTest(unittest.TestCase):
    def setUp(self):
        self.text = read("references/target-repo.md")

    def test_headings(self):
        for heading in ("## Resolve the target", "## Run against the target", "## Check where writes land",
                        "## Per session and per target", "## One issue in several repositories",
                        "## Ids Linear does not return", "## Each skill's opening step"):
            self.assertIn(heading, self.text)

    def test_commands(self):
        for command in ("git -C <directory> rev-parse --show-toplevel",
                        "git rev-parse --path-format=absolute --git-common-dir",
                        "git -C <target root> diff --cached --name-only", "git check-ignore -q",
                        "-R <owner>/<name>", "repos/<owner>/<name>/", "--hostname <host>"):
            self.assertIn(command, self.text)

    def test_a_cd_is_not_one_of_the_forms(self):
        body = section(self.text, "## Run against the target")
        self.assertIn("A `cd` is not one of the forms", body)
        self.assertNotRegex(self.text, r"(?m)^\s*cd \S")

    def test_event_without_a_path_and_the_question(self):
        body = section(self.text, "## Resolve the target")
        for phrase in ("nearest existing ancestor", "the target already used for that issue in this session",
                       "asks which repository the issue is being worked in", "never matched by similarity"):
            self.assertIn(phrase, body)

    def test_span_check_reads_every_contract(self):
        body = section(self.text, "## One issue in several repositories")
        for phrase in ("GitHub integration installed: true", "one issue per repository",
                       "spans repositories: <ID> (no record from <repository>)"):
            self.assertIn(phrase, body)

    def test_id_rules_and_both_next_steps(self):
        body = section(self.text, "## Ids Linear does not return")
        for phrase in ("team *id*", "never a key or a name", "the identifier Linear returns",
                       "sign in there", "validate-linear-settings", "migrate-linear-tracking"):
            self.assertIn(phrase, body)

    def test_every_skill_has_an_opening_step(self):
        body = section(self.text, "## Each skill's opening step")
        for skill in ("linear-tracking", "orient-spine", "setup-linear-tracking", "migrate-linear-tracking",
                      "validate-linear-settings", "setup-spine", "amend-spine"):
            self.assertIn("`%s`" % skill, body)
        self.assertIn("whether another repository was meant", body)

    def test_fallback_is_under_the_target(self):
        body = section(self.text, "## Per session and per target")
        for phrase in ("<target>/.scratch/<feature-slug>/issues/", "stage nothing", "SYNC-TODO:"):
            self.assertIn(phrase, body)


class PointerTest(unittest.TestCase):
    def test_home_block(self):
        text = read("templates/home-block.agents.md")
        self.assertTrue(text.startswith("<!-- linear-tracking-home:begin -->"))
        self.assertTrue(text.rstrip().endswith("<!-- linear-tracking-home:end -->"))
        for phrase in ("docs/agents/issue-tracker.md", "names Linear", "name that repository"):
            self.assertIn(phrase, text)
        self.assertNotIn("{{", text)
        self.assertLessEqual(len(text.splitlines()), 8)

    def test_tracking_block(self):
        text = read("templates/tracking-block.agents.md")
        self.assertIn("this repository's `docs/agents/issue-tracker.md`", text)
        self.assertIn("from whatever directory the session started in", text)

    def test_install_pointer_scopes_its_load_check(self):
        text = read("references/install-tracking-pointer.md")
        self.assertIn("a session that started in that repository", text)

    def test_no_dashes(self):
        for path in ("references/target-repo.md", "templates/home-block.agents.md",
                     "templates/tracking-block.agents.md"):
            for dash in DASHES:
                self.assertNotIn(dash, read(path), path)
```

- [ ] **Step 2: Run to verify failure:** `python3 -m unittest tests.test_target_repo_contract -v`. Expected: `FileNotFoundError` for `references/target-repo.md`.

- [ ] **Step 3: Write the files.**
  - `references/target-repo.md`: decisions 1 to 3, 5 to 10, and 12 as a procedure under the headings above. Under "Run against the target", name the per-call working-directory form exactly as Task 1 item 5 found it, and say why a `cd` is not a form (Claude Code's shell keeps a `cd` only inside the session's working directories). Under "Each skill's opening step", one bullet per skill from decision 12, and the order of sources for the target (named by your human partner; the contract or lifecycle step that started the run; the session's repository).
  - `templates/home-block.agents.md`: decision 11's one sentence inside the markers; no team, project, or setting.
  - `templates/tracking-block.agents.md`: decision 11's two phrases, nothing else changed; the block's markers stay byte for byte, since setup and migration replace by marker.
  - `references/install-tracking-pointer.md`: its last paragraph applies to a session that started in that repository; a home session is not expected to have a child's block in context.

- [ ] **Step 4: Run to verify pass:** the same command, then the whole suite.

- [ ] **Step 5: Commit**

```bash
git add references/target-repo.md templates/home-block.agents.md templates/tracking-block.agents.md references/install-tracking-pointer.md tests/test_target_repo_contract.py
git commit -m "docs(reference): add target repository resolution and the home pointer"
```

### Task 8: The folder-projects reference and the folder file template

**Files:**
- Create: `references/folder-projects.md`, `templates/folder-project.md`, `tests/test_folder_project_contract.py`

**Interfaces:**
- Produces: the headings later tasks cite: `## The folder file`, `## Which copy applies`, `## The project for a path`, `## Invalid files`, `## Where a new item is created`, `## Shared projects`, `## Rendering the file`.

- [ ] **Step 1: Write the failing tests.** The file imports `status_action as sa` as the promotion-path contract tests do.

```python
FOLDER_TEMPLATE = ROOT / "templates/folder-project.md"


class FolderTemplateTest(unittest.TestCase):
    def setUp(self):
        self.text = FOLDER_TEMPLATE.read_text()
        self.reference = read("references/folder-projects.md")

    def test_shape(self):
        self.assertTrue(self.text.startswith(sa.FOLDER_HEADING + "\n"))
        self.assertIn("- Project: `{{FOLDER_PROJECT_NAME}}` (id `{{FOLDER_PROJECT_ID}}`)", self.text)
        self.assertIn("- Shared with other repositories: `{{FOLDER_PROJECT_SHARED}}`", self.text)

    def test_placeholders_are_named_in_the_reference_only(self):
        found = set(re.findall(r"\{\{([A-Z_]+)\}\}", self.text))
        self.assertEqual(found, {"FOLDER_PROJECT_NAME", "FOLDER_PROJECT_ID", "FOLDER_PROJECT_SHARED"})
        self.assertEqual(set(re.findall(r"\{\{(FOLDER_[A-Z_]+)\}\}", self.reference)), found)
        for path in ("skills/setup-linear-tracking/SKILL.md", "skills/migrate-linear-tracking/SKILL.md"):
            self.assertNotIn("{{FOLDER_", read(path), path)

    def test_rendered_file_is_one_the_action_can_use(self):
        text = (self.text.replace("{{FOLDER_PROJECT_NAME}}", "Design System")
                .replace("{{FOLDER_PROJECT_ID}}", "proj-ds").replace("{{FOLDER_PROJECT_SHARED}}", "yes"))
        self.assertEqual(sa.folder_projects({"ui/linear-project.md": text}),
                         ([sa.FolderProject("ui/linear-project.md", "proj-ds", True)], []))

    def test_unrendered_file_is_placeholder_values(self):
        _, lines = sa.folder_projects({"ui/linear-project.md": self.text})
        self.assertEqual(lines, ["folder project ignored: ui/linear-project.md (placeholder values)"])


class FolderReferenceTest(unittest.TestCase):
    def setUp(self):
        self.text = read("references/folder-projects.md")

    def test_headings(self):
        for heading in ("## The folder file", "## Which copy applies", "## The project for a path",
                        "## Invalid files", "## Where a new item is created", "## Shared projects",
                        "## Rendering the file"):
            self.assertIn(heading, self.text)

    def test_commands_and_strings(self):
        for phrase in ("git ls-files ':(glob)**/linear-project.md'",
                       "git diff --name-status <remote>/<entry branch> -- ':(glob)**/linear-project.md'",
                       "# Linear project for this folder", "SYNC-TODO: confirm project for <ID>",
                       "Project: <name> (id <id>)", "SYNC-TODO: folder project text not installed"):
            self.assertIn(phrase, self.text)

    def test_stale_copy_check_asks_on_d_and_m_not_a(self):
        body = section(self.text, "## Which copy applies")
        for phrase in ("`D`", "`M`", "`A`", "no question is asked", "one local read with no fetch"):
            self.assertIn(phrase, body)

    def test_creation_rules(self):
        body = section(self.text, "## Where a new item is created")
        for phrase in ("An existing issue keeps its project", "Children follow their parent",
                       "with no question", "one question before the write", "evidence, never authority",
                       "do not count", "passed explicitly"):
            self.assertIn(phrase, body)

    def test_same_team_and_thin_file(self):
        body = section(self.text, "## The folder file")
        for phrase in ("same team", "never has a contract of its own", "`Also works issues from`"):
            self.assertIn(phrase, body)

    def test_shared_projects(self):
        body = section(self.text, "## Shared projects")
        for phrase in ("claimed, no branch here", "/pull/", "path record", "neither followed nor reported",
                       "Ready for Dev", "Project spine (<owner>/<name>): <link>"):
            self.assertIn(phrase, body)
        self.assertNotIn("assigned to the viewer ties", body)

    def test_no_dashes(self):
        for path in ("references/folder-projects.md", "templates/folder-project.md"):
            for dash in (chr(0x2014), chr(0x2013)):
                self.assertNotIn(dash, read(path), path)
```

- [ ] **Step 2: Run to verify failure:** `python3 -m unittest tests.test_folder_project_contract -v`. Expected: `FileNotFoundError`.

- [ ] **Step 3: Write the files.** `templates/folder-project.md` is the spec's "File shapes" block, character for character. `references/folder-projects.md` carries decisions 13 to 22 and 25 under the headings above; "Rendering the file" names the three placeholders, the checks a folder must pass before a file is written (an existing directory inside the target, not its root, not inside another repository, not nested with another folder project), and that the file lands with the contract on the entry branch first. "Shared projects" states the three ties, says that the assignee ties nothing, and gives the limit decision 25 names.

- [ ] **Step 4: Run to verify pass:** the same command, then the whole suite.

- [ ] **Step 5: Commit**

```bash
git add references/folder-projects.md templates/folder-project.md tests/test_folder_project_contract.py
git commit -m "docs(reference): add folder projects and the folder file template"
```

### Task 9: Fundamentals

**Files:**
- Modify: `references/fundamentals.md`
- Test: `tests/test_target_repo_contract.py`

- [ ] **Step 1: Write the failing tests**

```python
class FundamentalsTest(unittest.TestCase):
    def setUp(self):
        self.text = read("references/fundamentals.md")

    def test_config_as_flag_is_per_repository(self):
        body = section(self.text, "## Config-as-flag")
        for phrase in ("when work first belongs to it", "a repository without one is untracked",
                       "one home project", "another project of the same team",
                       "except what a folder project receives or what follows this repository's to-spec parent"):
            self.assertIn(phrase, body)
        self.assertNotIn("one repo binds to exactly one project", self.text)

    def test_pointers(self):
        for heading in ("## Lifecycle skill and activation", "## Escalation criteria"):
            self.assertIn("home pointer", section(self.text, heading), heading)

    def test_counts_do_not_change(self):
        self.assertIn("ten invariants", self.text)
        self.assertEqual(len(re.findall(r"(?m)^## ", self.text)), 11)
```

  Confirm the section headings with `grep -n "^## " references/fundamentals.md` before writing the test, and use the file's own spellings.

- [ ] **Step 2: Run to verify failure:** `python3 -m unittest tests.test_target_repo_contract.FundamentalsTest -v`. Expected: the first two tests fail.

- [ ] **Step 3: Edit.** Decision 30, sentence by sentence: the three "Config-as-flag" sentences; "Entity mapping" (a retired spec's Document sits in its parent's project under decision 19's test); "Lifecycle skill and activation" (the optional home pointer); "Escalation criteria" (the home pointer beside the tracking pointer for a session that started outside the repository). Change nothing else.

- [ ] **Step 4: Run to verify pass:** the whole suite; `test_fundamentals_invariant` and `test_fundamentals_keeps_eleven_sections` must stay green.

- [ ] **Step 5: Commit**

```bash
git add references/fundamentals.md tests/test_target_repo_contract.py
git commit -m "docs(fundamentals): make config-as-flag per repository and allow a folder project"
```

### Task 10: The contract template, its sections, and the examples

**Files:**
- Modify: `templates/issue-tracker.linear.md`, `templates/spine-section.linear.md`, `templates/wayfinding-section.linear.md`, `docs/examples/issue-tracker.simple.md`, `docs/examples/issue-tracker.powertrain.md`
- Modify (one sentence each, so the placeholder sets stay equal): `skills/setup-linear-tracking/SKILL.md` step 6, `skills/migrate-linear-tracking/SKILL.md`
- Test: `tests/test_folder_project_contract.py`, `tests/test_promotion_path_contract.py`, `tests/test_status_action_parse.py`

**Interfaces:**
- Produces: the installed-contract text Tasks 15 and 17 detect, including the lead `**Which project a new item goes to.**`.

- [ ] **Step 1: Write the failing tests**

```python
TRACKER = ROOT / "templates/issue-tracker.linear.md"


class ContractTemplateTest(unittest.TestCase):
    def setUp(self):
        self.text = TRACKER.read_text()
        self.where = section(self.text, "## Where issues live")

    def test_opening_paragraph_names_this_repository(self):
        opening = self.text[:self.text.index("## Where issues live")]
        self.assertIn("relative to this repository's root", opening)
        self.assertIn("whatever directory the session started in", opening)

    def test_shared_line_follows_the_project_line(self):
        lines = self.where.splitlines()
        index = next(i for i, l in enumerate(lines) if l.startswith("- Project:"))
        self.assertEqual(lines[index + 1], "- Shared with other repositories: `{{PROJECT_SHARED}}`")

    def test_routing_paragraph(self):
        self.assertIn("unless a folder project receives it or it follows this repository's to-spec parent", self.where)
        lead = "**Which project a new item goes to.**"
        self.assertIn(lead, self.where)
        routing = self.where[self.where.index(lead):]
        for phrase in ("with no question", "linear-project.md", "# Linear project for this folder",
                       "git ls-files ':(glob)**/linear-project.md'",
                       "git diff --name-status <remote>/<entry branch> -- ':(glob)**/linear-project.md'",
                       "An existing issue keeps its project", "one question before the write",
                       "SYNC-TODO: confirm project for <ID>", "same team"):
            self.assertIn(phrase, routing)
        self.assertLess(routing.index("with no question"), routing.index("linear-project.md"))

    def test_parent_is_defined_by_team_and_permalink(self):
        body = section(self.text, "## Publishing specs (to-spec)")
        self.assertIn("an issue on the configured team", body)
        self.assertNotIn("an issue in the configured project", body)
        self.assertIn("without regard to case", body)

    def test_no_sentence_says_the_configured_project(self):
        self.assertNotIn("the configured project", self.text)

    def test_creation_and_search_wording(self):
        self.assertIn('the project the rules under "Where issues live" give', self.text)
        self.assertIn("this repository's projects", self.text)

    def test_fallback_is_in_this_repository(self):
        body = section(self.text, "## How to talk to Linear")
        self.assertIn("this repository's `.scratch/", body)

    def test_retry_check_matches_title_and_parent(self):
        body = section(self.text, "## Retiring specs and plans")
        self.assertIn("whose preface names this parent issue's URL", body)
        self.assertNotIn("caught by title dedup", body)

    def test_inserted_sections(self):
        spine = read("templates/spine-section.linear.md")
        self.assertGreaterEqual(spine.count("for this repository"), 2)
        wayfinding = read("templates/wayfinding-section.linear.md")
        self.assertIn("this repository's projects", wayfinding)
        self.assertIn("confirmed with your human partner", wayfinding)
        self.assertNotIn("the configured project", wayfinding)

    def test_examples_carry_the_shared_line(self):
        for path in ("docs/examples/issue-tracker.simple.md", "docs/examples/issue-tracker.powertrain.md"):
            self.assertRegex(read(path), r"(?m)^- Shared with other repositories: `(yes|no)`$", path)
```

  Also, in the existing tests:
  - `tests/test_promotion_path_contract.py`: add `"PROJECT_SHARED": "no"` to `rendered`; rename `test_lists_seven_placeholders_and_default_branch_resolution` to `test_lists_eight_placeholders_and_default_branch_resolution` and add `PROJECT_SHARED` to its tuple.
  - `tests/test_status_action_parse.py`: add `"PROJECT_SHARED": "no"` to `contract_text`'s map.
  - `tests/test_completion_scope_contract.py::test_placeholders`: add `PROJECT_SHARED` to the minimum set.

- [ ] **Step 2: Run to verify failure:** `python3 -m unittest tests.test_folder_project_contract.ContractTemplateTest tests.test_completion_scope_contract tests.test_promotion_path_contract -v`. Expected: the new class fails, and so does the renamed placeholder test.

- [ ] **Step 3: Edit the template**, following the spec's "File shapes" and the `templates/issue-tracker.linear.md` entry under "Changed files":
  - the opening paragraph gains decision 4's sentence;
  - "Where issues live": the shared line; the reworded home-project paragraph; the routing paragraph, opening with the lead and with the no-folder-file sentence, then what a folder file is, how the project for a path is found, the creation rules of decision 19, and the stale-copy check of decision 17;
  - "How to talk to Linear" item 3: the fallback path is in this repository and Git-ignored;
  - "Publishing specs (to-spec)": step 4 and its `SYNC-TODO` line, the parent definition, and "Finding and reading a spec parent" (search the team, without regard to case, keep the issues whose permalink names this repository);
  - "Publishing tickets (to-tickets)": the sub-issue bullet (children follow their parent under decision 19's test);
  - the Completion bullet's parent clause;
  - "Retiring specs and plans": step 3 (the Document's project) and the retry sentence (decision 26);
  - every remaining "the configured project" reworded for what it does: creation, search, or definition.

  Then `templates/spine-section.linear.md` ("for this repository" in the orientation bullet and the amendment bullet), `templates/wayfinding-section.linear.md` (the map's project, finding live maps in this repository's projects, the shared confirmation), and the shared line in both examples' "Where issues live" lists. The insertion markers `<!-- WAYFINDING-SECTION` and `<!-- SPINE-SECTION` stay untouched.

- [ ] **Step 4: Name the placeholder in both skills.** Add `{{PROJECT_SHARED}}` to the placeholder list in setup's step 6 and to the migrate skill's contract values, one sentence each. Tasks 16 and 17 write the questions that produce the value.

- [ ] **Step 5: Run to verify pass:** the whole suite, including `test_rendered_template_parses_to_one_row`, `test_markers_intact`, and `test_no_em_dash_outside_the_existing_literal`.

- [ ] **Step 6: Commit**

```bash
git add templates/issue-tracker.linear.md templates/spine-section.linear.md templates/wayfinding-section.linear.md docs/examples/issue-tracker.simple.md docs/examples/issue-tracker.powertrain.md skills/setup-linear-tracking/SKILL.md skills/migrate-linear-tracking/SKILL.md tests/
git commit -m "docs(template): route new work by folder project and name the target repository in the contract"
```

### Task 11: GraphQL recipes

**Files:**
- Modify: `references/graphql.md`
- Test: `tests/test_folder_project_contract.py`

**Interfaces:**
- Consumes: Task 1 items 1 and 3; `LinearClient.spec_parents`'s query from Task 4.

- [ ] **Step 1: Write the failing tests**

```python
class GraphqlTest(unittest.TestCase):
    def setUp(self):
        self.text = read("references/graphql.md")

    def test_no_recipe_filters_by_team_key(self):
        self.assertNotIn('team: { key: { eq: "TEAM_KEY" } }', self.text)
        self.assertGreaterEqual(self.text.count('team: { id: { eq: "TEAM_ID" } }'), 6)

    def test_spec_parent_lookup_searches_the_team(self):
        body = section(self.text, "## Lifecycle reads")
        self.assertIn("containsIgnoreCase", body)
        self.assertNotIn('project: { id: { eq: "PROJECT_ID" } }, description:', body)

    def test_back_link_format(self):
        self.assertIn("Project spine (OWNER/NAME): LINK", self.text)
        self.assertNotIn("\\n\\nProject spine: LINK", self.text)

    def test_orientation_reads_what_the_tie_test_needs(self):
        body = section(self.text, "## Spine")
        for field in ("description", "parent { ", "attachments"):
            self.assertIn(field, body)

    def test_status_action_section_lists_the_new_reads(self):
        body = section(self.text, "## Status Action")
        self.assertIn("containsIgnoreCase", body)
        self.assertIn("once per project", body)

    def test_create_notes_pass_the_project(self):
        self.assertIn("this repository's projects", self.text)
```

- [ ] **Step 2: Run to verify failure:** `python3 -m unittest tests.test_folder_project_contract.GraphqlTest -v`.

- [ ] **Step 3: Edit**, per the `references/graphql.md` entry under "Changed files":
  - the Wayfinding live-map query and the five Spine queries move from the team key to the team id, and the live-map query runs across this repository's projects;
  - the spec-parent lookup filters by team and matches without regard to case;
  - the create-issue and `documentCreate` notes say `projectId` is the project the contract's routing rule gives, always passed;
  - the Spine section's In Progress query returns the description, the parent's description, and attachments; the project-scoped queries run once per project or with an `in` filter, as Task 1 item 3 found;
  - the back-link mutation's literal becomes `Project spine (OWNER/NAME): LINK`;
  - the Status Action section gains the per-project listing and the permalink listing, copied from the client's queries as `test_recipes_copy_the_client_queries` requires for the existing ones.

  Validate each changed document against Linear's schema as the team-scope work did, or mark it unverified in `tests/folder-project-validation.md`.

- [ ] **Step 4: Run to verify pass:** the whole suite, `MergedReadTest` included.

- [ ] **Step 5: Commit**

```bash
git add references/graphql.md tests/test_folder_project_contract.py
git commit -m "docs(graphql): filter by team id, find spec parents on the team, and read every project"
```

### Task 12: The lifecycle skill and PR review

**Files:**
- Modify: `skills/linear-tracking/SKILL.md`, `skills/linear-tracking/agents/openai.yaml` (only if it restates the description), `references/pr-review.md`
- Test: `tests/test_target_repo_contract.py`, `tests/lifecycle-scenarios.md`

- [ ] **Step 1: Write the failing tests**

```python
class LifecycleSkillTest(unittest.TestCase):
    def setUp(self):
        self.text = read("skills/linear-tracking/SKILL.md")
        self.front = self.text.split("---")[1]

    def test_description_reaches_outside_the_working_directory(self):
        self.assertIn("including one outside the working directory", self.front)
        self.assertNotIn("in a repository whose docs/agents/issue-tracker.md names Linear", self.front)

    def test_cites_both_references(self):
        self.assertIn("references/target-repo.md", self.text)
        self.assertIn("references/folder-projects.md", self.text)

    def test_step_one_and_three(self):
        for phrase in ("ends tracking for that repository only", "SYNC-TODO: folder project text not installed",
                       "team id", "one of this repository's projects", "GitHub integration installed"):
            self.assertIn(phrase, self.text)
        self.assertNotIn("Everything you create still goes in the home project", self.text)

    def test_guards_for_older_contracts(self):
        paragraph = next(p for p in self.text.split("\n\n") if p.startswith("Whatever the contract's version"))
        self.assertIn("the project does not matter", paragraph)
        self.assertIn("whose preface names this parent issue's URL", paragraph)

    def test_failure_and_recovery_is_under_the_target(self):
        body = section(self.text, "## Failure and recovery")
        for phrase in ("git check-ignore -q", "Project: <name> (id <id>)", "names the target"):
            self.assertIn(phrase, body)

    def test_finish_once_spans_repositories(self):
        self.assertIn("each repository's commits", section(self.text, "## Finish once"))

    def test_pr_review_names_the_target(self):
        self.assertIn("-R <owner>/<name>", read("references/pr-review.md"))
```

- [ ] **Step 2: Run to verify failure:** `python3 -m unittest tests.test_target_repo_contract.LifecycleSkillTest -v`.

- [ ] **Step 3: Edit**, site by site from the `skills/linear-tracking/SKILL.md` entry under "Changed files": the frontmatter `description`; step 1; step 3 (the target's branch, the team id comparison and the mismatch rule, the span check, the stale-team hint, the routing rule in place of "Everything you create still goes in the home project"); step 5 (the plugin's `references/graphql.md` supplies the recipes this design changes when the repository's copy is older); the boundary rows that hand off to another skill name the target root; "Finish once"; the "Whatever the contract's version" paragraph; "Failure and recovery"; the closing sentence on creating issues. Keep the description within the length both agents accept, and compare `agents/openai.yaml` with it. In `references/pr-review.md`, every GitHub read names the target repository.

- [ ] **Step 4: Add the lifecycle scenarios** the spec's Testing section lists to `tests/lifecycle-scenarios.md`: Start work on an issue in a shared project with no branch here; the id rule; an event with no path; the span check.

- [ ] **Step 5: Run to verify pass:** the whole suite, `LifecycleTest` and `test_lifecycle_boundary` included.

- [ ] **Step 6: Commit**

```bash
git add skills/linear-tracking references/pr-review.md tests/test_target_repo_contract.py tests/lifecycle-scenarios.md
git commit -m "docs(lifecycle): track work in the target repository and route creation by the contract"
```

### Task 13: Orientation

**Files:**
- Modify: `skills/orient-spine/SKILL.md`
- Test: `tests/test_folder_project_contract.py`

- [ ] **Step 1: Write the failing tests**

```python
class OrientationTest(unittest.TestCase):
    def setUp(self):
        self.text = read("skills/orient-spine/SKILL.md")

    def test_opening_step_and_question(self):
        self.assertIn("references/target-repo.md", self.text)
        self.assertIn("whether another repository was meant", self.text)

    def test_reads_every_project(self):
        for phrase in ("git ls-files ':(glob)**/linear-project.md'", "this repository's projects",
                       "`Project` column", "folder project not on entry branch: <path>",
                       "folder project missing here: <path>"):
            self.assertIn(phrase, self.text)
        self.assertNotIn("scoped to the home project", self.text)

    def test_claim_check_in_a_shared_project(self):
        body = self.text[self.text.index("### 3. Claim check"):self.text.index("### 4.")]
        for phrase in ("claimed, no branch here", "/pull/", "path record", "`Spec:` permalink",
                       "team id"):
            self.assertIn(phrase, body)
        self.assertNotIn("assigned to the viewer", body)

    def test_offer_skips_the_neutral_class(self):
        body = self.text[self.text.index("### 6. Offers, after the briefing"):]
        self.assertIn("claimed, no branch here", body)

    def test_writes_nothing(self):
        self.assertIn("Writes nothing", self.text)
```

  Confirm the last phrase with `grep -n "rites nothing" skills/orient-spine/SKILL.md` and use the skill's own spelling.

- [ ] **Step 2: Run to verify failure:** `python3 -m unittest tests.test_folder_project_contract.OrientationTest -v`.

- [ ] **Step 3: Edit**, from the `skills/orient-spine/SKILL.md` entry under "Changed files": section 1 step 1 (the opening target step and decision 12's question); steps 2 and 4 (the target's contract and folder files, the shared lines, the entry-branch comparison of folder files, only where it already fetches for a GitHub remote); section 2 (views across this repository's projects, the extras bullet, open parents in a shared project, the project update stays the home project's); section 3 (commands against the target, branch tokens resolved on the team id, the three ties, `claimed, no branch here`, a folder project treated as this repository's for `branch without claim` and `outside project`); section 5 (the `Project` column and the one line naming the shared projects); section 6. With no folder file and no shared line the briefing is exactly today's: say so in the skill.

- [ ] **Step 4: Run to verify pass:** the whole suite, `test_orientation_reports_obligations` and `test_orient_spine` included.

- [ ] **Step 5: Commit**

```bash
git add skills/orient-spine/SKILL.md tests/test_folder_project_contract.py
git commit -m "docs(orientation): cover folder projects and quiet claims that belong to another repository"
```

### Task 14: The spine skills and the back-link

**Files:**
- Modify: `skills/setup-spine/SKILL.md`, `skills/amend-spine/SKILL.md`
- Test: `tests/test_target_repo_contract.py`

- [ ] **Step 1: Write the failing tests**

```python
class SpineSkillsTest(unittest.TestCase):
    def test_opening_step_and_back_link(self):
        for path in ("skills/setup-spine/SKILL.md", "skills/amend-spine/SKILL.md"):
            text = read(path)
            self.assertIn("references/target-repo.md", text, path)
            self.assertIn("whether another repository was meant", text, path)
            self.assertIn("Project spine (<owner>/<name>): <link>", text, path)

    def test_an_old_line_counts_or_is_left_alone(self):
        for path in ("skills/setup-spine/SKILL.md", "skills/amend-spine/SKILL.md"):
            text = read(path)
            self.assertIn("counts as present", text, path)
            self.assertIn("left alone", text, path)

    def test_back_link_goes_on_the_home_project_only(self):
        self.assertIn("home project only", read("skills/setup-spine/SKILL.md"))
```

- [ ] **Step 2: Run to verify failure:** `python3 -m unittest tests.test_target_repo_contract.SpineSkillsTest -v`.

- [ ] **Step 3: Edit.** Both skills gain the opening target step. The back-link format changes in `setup-spine` steps 6 and 7 and in `amend-spine`'s project-description offer: an existing `Project spine: <link>` line whose link is this repository's counts as present and is not rewritten; one whose link is another repository's is left alone and the new line is appended. Each skill's own checks on its paths stay, run with the forms in `references/target-repo.md`.

- [ ] **Step 4: Run to verify pass:** the whole suite, `test_setup_spine` and `test_amend_spine` included.

- [ ] **Step 5: Commit**

```bash
git add skills/setup-spine/SKILL.md skills/amend-spine/SKILL.md tests/test_target_repo_contract.py
git commit -m "docs(spine): run against the target repository and name the repository in the back-link"
```

### Task 15: Validation rows

**Files:**
- Modify: `references/settings-validation.md`, `skills/validate-linear-settings/SKILL.md`, `tests/settings-validation-scenarios.md`
- Test: `tests/test_folder_project_contract.py`

- [ ] **Step 1: Write the failing tests**

```python
ROWS = ("| Folder projects / local |", "| Folder projects / entry branch |", "| Folder projects / team |",
        "| Folder projects / contract text |", "| Shared line / local |", "| Shared line / project |")


class ValidationTest(unittest.TestCase):
    def setUp(self):
        self.text = read("references/settings-validation.md")

    def row(self, name):
        return next(line for line in self.text.splitlines() if line.startswith(name))

    def test_rows_exist(self):
        for name in ROWS:
            self.assertIn(name, self.text)

    def test_results(self):
        self.assertIn("`N/A`", self.row(ROWS[0]))
        self.assertIn("`FAIL`", self.row(ROWS[0]))
        self.assertIn("listed as ignored", self.row(ROWS[0]))
        self.assertIn("`WARN`", self.row(ROWS[1]))
        self.assertIn("`FAIL`", self.row(ROWS[2]))
        self.assertIn("**Which project a new item goes to.**", self.row(ROWS[3]))
        self.assertIn("`FAIL`", self.row(ROWS[3]))
        self.assertIn("read as `no`", self.row(ROWS[4]))
        self.assertIn("nothing verifies it", self.row(ROWS[5]))

    def test_action_failure_lines_are_listed(self):
        body = section(self.text, "## Status Action reports")
        for line in ("folder project ignored: <path> (<reason>)", "folder project not found: <path>",
                     "run stopped: home project not found"):
            self.assertIn(line, body)

    def test_glossary_follows_the_new_rules(self):
        body = section(self.text, "## Status Action reports")
        self.assertNotIn("parent in the configured project", body)
        self.assertIn("neither followed nor reported", body)

    def test_skill_lists_the_rows_and_asks_for_its_repository(self):
        skill = read("skills/validate-linear-settings/SKILL.md")
        self.assertIn("Folder projects", skill)
        self.assertIn("Shared line", skill)
        self.assertIn("whether another repository was meant", skill)

    def test_scenarios_cover_each_row(self):
        scenarios = read("tests/settings-validation-scenarios.md")
        for name in ROWS:
            self.assertIn(name.strip("| "), scenarios)
```

- [ ] **Step 2: Run to verify failure:** `python3 -m unittest tests.test_folder_project_contract.ValidationTest -v`.

- [ ] **Step 3: Edit.** Add the six rows from decision 29's table, word for word in their Expectation and Result rules, naming the lead in the contract-text row. Also: the report header lists this repository's projects; the `parent not followed` and `spec in another repository` glossary lines; the branch-structure sample ("One existing, in-scope sample suffices") drawn from any of this repository's projects; the repository property's `linear-project` value compared with the home project only; decision 12's question in the skill. The skill stays read-only. If Task 1 item 1 failed, add the fallback row here.

- [ ] **Step 4: Run to verify pass:** the whole suite, the existing `ValidationTest` in `tests/test_promotion_path_contract.py` included.

- [ ] **Step 5: Commit**

```bash
git add references/settings-validation.md skills/validate-linear-settings/SKILL.md tests/settings-validation-scenarios.md tests/test_folder_project_contract.py
git commit -m "docs(validation): audit folder project files and the shared line"
```

### Task 16: Setup

**Files:**
- Modify: `skills/setup-linear-tracking/SKILL.md`
- Test: `tests/test_folder_project_contract.py`

- [ ] **Step 1: Write the failing tests** (copy `subsection` from `tests/test_promotion_path_contract.py`)

```python
class SetupTest(unittest.TestCase):
    def setUp(self):
        self.text = read("skills/setup-linear-tracking/SKILL.md")

    def test_step_one_confirms_the_target(self):
        body = subsection(self.text, "### 1. Verify Linear access")
        self.assertIn("references/target-repo.md", body)
        self.assertIn("gets a yes before it provisions anything", body)

    def test_folder_step_follows_extra_projects(self):
        self.assertLess(self.text.index("### 5b. Offer extra work projects"),
                        self.text.index("### 5e. Offer folder projects"))
        body = subsection(self.text, "### 5e. Offer folder projects")
        for phrase in ("Default none", "same team", "references/folder-projects.md", "never infers",
                       "Shared with other repositories"):
            self.assertIn(phrase, body)

    def test_step_six_stages_and_lands_the_folder_files(self):
        body = subsection(self.text, "### 6. Write the config files")
        self.assertIn("{{PROJECT_SHARED}}", body)
        self.assertIn("linear-project.md", body)
        self.assertIn("contract-only PR", body)
        self.assertIn("any folder file", body)

    def test_common_mistakes_tells_extras_from_folder_projects(self):
        self.assertIn("a folder file is for creating", self.text.lower())
```

  The new step is numbered `5e` so that 5c and 5d keep their headings, which existing tests cite; the spec asks only that it come after 5b.

- [ ] **Step 2: Run to verify failure:** `python3 -m unittest tests.test_folder_project_contract.SetupTest -v`.

- [ ] **Step 3: Edit.** Step 1 names the target root and its remote and gets a yes before provisioning. The new step asks whether any folder belongs to a different project of the same team, with the checks and rendering in `references/folder-projects.md`, and asks the shared question for the home project and for each folder project. Step 6 renders `{{PROJECT_SHARED}}`, stages each folder file with the contract, and its item 6 lands the contract, the workflow file, and any folder file on the entry branch first and then through the contract-only PR. The Common Mistakes row on extras says which line is for working and which file is for creating.

- [ ] **Step 4: Run to verify pass:** the whole suite, `SetupTest` in `tests/test_promotion_path_contract.py` and `test_placeholders` included.

- [ ] **Step 5: Commit**

```bash
git add skills/setup-linear-tracking/SKILL.md tests/test_folder_project_contract.py
git commit -m "docs(setup): confirm the target and offer folder projects"
```

### Task 17: Migration

**Files:**
- Modify: `skills/migrate-linear-tracking/SKILL.md`, `references/migrate-retrofit.md`, `references/migrate-scratch.md`, `references/migrate-superpowers.md`
- Test: `tests/test_folder_project_contract.py`

- [ ] **Step 1: Write the failing tests**

```python
class MigrationTest(unittest.TestCase):
    def setUp(self):
        self.skill = read("skills/migrate-linear-tracking/SKILL.md")
        self.retrofit = read("references/migrate-retrofit.md")
        self.detection = section(self.retrofit, "## Detection")

    def test_two_named_edit_sets(self):
        for phrase in ("**Target-repository text.**", "**Folder project text.**",
                       "SYNC-TODO: target repository text not installed",
                       "SYNC-TODO: folder project text not installed",
                       "**Which project a new item goes to.**"):
            self.assertIn(phrase, self.detection)

    def test_extras_edit_carries_the_line_alone(self):
        line = next(l for l in self.detection.splitlines() if "Also works issues from" in l and l.startswith("- "))
        self.assertNotIn("home-project paragraph", line)
        self.assertIn("the line alone", line)

    def test_never_a_folder_file_without_its_edit_set(self):
        self.assertIn("never writes a folder file unless the folder-project edit set", self.retrofit)
        self.assertIn("never moves an issue", self.retrofit)

    def test_landing_order_and_inventory(self):
        landing = next(l for l in self.detection.splitlines() if l.startswith("- Landing order:"))
        self.assertIn("any folder file", landing)
        inventory = section(self.retrofit, "## Inventory")
        for phrase in ("folder project", "team's id", "this repository's projects"):
            self.assertIn(phrase, inventory)

    def test_skill(self):
        for phrase in ("references/target-repo.md", "{{PROJECT_SHARED}}", "linear-project.md",
                       "any folder file", "contract-only PR"):
            self.assertIn(phrase, self.skill)
        self.assertNotIn("issues created in the configured project", self.skill)

    def test_import_lanes_follow_the_routing_rule(self):
        for path in ("references/migrate-scratch.md", "references/migrate-superpowers.md"):
            text = read(path)
            self.assertNotIn("n the configured project", text, path)
        self.assertIn("Project: <name> (id <id>)", read("references/migrate-scratch.md"))
```

- [ ] **Step 2: Run to verify failure:** `python3 -m unittest tests.test_folder_project_contract.MigrationTest -v`.

- [ ] **Step 3: Edit.**
  - `references/migrate-retrofit.md`, Detection: the two edit sets of decision 28, each one approved set shown as exact diffs wherever the installed text differs, each with its decline `SYNC-TODO`; the `Also works issues from` bullet proposes the line alone. The "Landing order" bullet: folder files ride the contract-only PR. Inventory step 1: folder projects validated against live Linear like the home project, corrections proposed at the confirm gate. Step 2: an identifier is kept only when the issue it resolves to carries the derived team's id. Step 3: the backfill destination (the home project, or the parent's project for a sub-issue whose parent sits in a folder project, changeable per item). "Only this repository's maps": a map in a shared project is kept only when its identifier appears in this repository's files or branches. Removing a folder project is deleting the file, and migration offers to add the project to `Also works issues from`.
  - `skills/migrate-linear-tracking/SKILL.md`: the opening target step; the manifest header names the target root and remote; the folder-file inventory and the shared question in the contract values; Execute's import line follows the routing rule and names any destination that departs from a parent's in the manifest; both statements of the landing order and the contract-only PR parenthesis ("the contract, the workflow file, and any folder file, nothing else").
  - `references/migrate-scratch.md` and `references/migrate-superpowers.md`: the mapping rows that create issues follow decision 19; the Scratch lane reads a fallback file's `Project:` line and asks when the id is no longer one of this repository's projects.

- [ ] **Step 4: Run to verify pass:** the whole suite, `MigrationTest` in `tests/test_promotion_path_contract.py` (which asserts `contract-only PR` and distinct `SYNC-TODO` lines) and `test_setup_and_migration_opt_in` included.

- [ ] **Step 5: Commit**

```bash
git add skills/migrate-linear-tracking/SKILL.md references/migrate-retrofit.md references/migrate-scratch.md references/migrate-superpowers.md tests/test_folder_project_contract.py
git commit -m "docs(migration): propose the target-repository and folder-project edit sets"
```

### Task 18: README, scenarios, and earlier-spec annotations

**Files:**
- Modify: `README.md`, `docs/specs/2026-09-20-require-project-design.md`, `docs/specs/2026-10-26-team-scope-and-repo-property-design.md`, `docs/specs/2026-10-27-promotion-path-design.md`
- Create: `tests/target-repo-scenarios.md`, `tests/folder-project-scenarios.md`
- Test: `tests/test_target_repo_contract.py`

- [ ] **Step 1: Write the failing tests**

```python
def test_names():
    names = set()
    for path in (ROOT / "tests").glob("test_*.py"):
        names.update(re.findall(r"(?m)^\s+def (test_\w+)\(", path.read_text()))
    return names


class PackagingTest(unittest.TestCase):
    def test_readme(self):
        readme = read("README.md")
        for phrase in ("### Home repositories", "<!-- linear-tracking-home:begin -->", "linear-project.md",
                       "references/target-repo.md", "references/folder-projects.md",
                       "tests/target-repo-scenarios.md", "tests/folder-project-scenarios.md",
                       "at user level, or in the home repository"):
            self.assertIn(phrase, readme)
        numbers = [int(n) for n in re.findall(r"(?m)^(\d+)\. ", section(readme, "## Acceptance test"))]
        self.assertEqual(sorted(numbers), list(range(1, 36)))

    def test_scenario_files_are_tagged(self):
        known = test_names()
        for path in ("tests/target-repo-scenarios.md", "tests/folder-project-scenarios.md"):
            rows = re.findall(r"(?m)^(\d+)\. (.+)$", read(path))
            self.assertEqual([int(n) for n, _ in rows], list(range(1, len(rows) + 1)), path)
            self.assertGreaterEqual(len(rows), 20, path)
            for number, text in rows:
                tags = re.findall(r"`unit: (test_\w+)`|`(simulated)`|`(live)`", text)
                self.assertTrue(tags, "%s scenario %s has no tag" % (path, number))
                for unit, _, _ in tags:
                    if unit:
                        self.assertIn(unit, known, "%s scenario %s" % (path, number))

    def test_earlier_specs_are_annotated_not_rewritten(self):
        for path in ("docs/specs/2026-09-20-require-project-design.md",
                     "docs/specs/2026-10-26-team-scope-and-repo-property-design.md",
                     "docs/specs/2026-10-27-promotion-path-design.md"):
            status = next(l for l in read(path).splitlines() if l.startswith("**Status:**"))
            self.assertIn("2026-11-28-target-repo-and-folder-projects-design.md", status, path)
```

  The count check reflects the 30 scenarios the "Acceptance test" section holds today (21 and 22 appear out of order, hence the sort) plus five.

- [ ] **Step 2: Run to verify failure:** `python3 -m unittest tests.test_target_repo_contract.PackagingTest -v`.

- [ ] **Step 3: Write the scenario files.** One numbered line per case in the spec's Testing section, each tagged `unit: <test name>` where a script or phrase test covers it, `simulated` for a scratch repository with supplied Linear responses, or `live`. `tests/target-repo-scenarios.md` covers the first Testing bullet; `tests/folder-project-scenarios.md` the second. Follow `tests/promotion-path-scenarios.md` for the layout.

- [ ] **Step 4: Edit the README.** The home-project statement under "How it works"; a "Home repositories" subsection with the home block for copying, the outside-frameworks caveat, the one-target-per-run rule, and where the plugin must be enabled, each stated as Task 1 items 6 and 7 found; the file table (two references, two templates); scenarios 31 to 35 after scenario 30 (a home session tracking a child's change; a skill asking for its repository; `/to-spec` and `/to-tickets` creating in a folder project; orientation across two projects; the shared line silencing one warning and not another), each with both agents' invocation forms; "Out of scope" says a repository creates in its home project or a folder project.

- [ ] **Step 5: Annotate the three earlier specs.** Append to each `**Status:**` line one sentence naming this spec and the sentences it supersedes, as listed under "Earlier specs, Status annotations only" in the spec. Edit nothing in their bodies, and leave `docs/plans/` untouched.

- [ ] **Step 6: Run to verify pass:** the whole suite.

- [ ] **Step 7: Commit**

```bash
git add README.md docs/specs tests/target-repo-scenarios.md tests/folder-project-scenarios.md tests/test_target_repo_contract.py
git commit -m "docs: document home repositories and folder projects, with scenarios"
```

### Task 19: Release, verification, and the validation records

**Files:**
- Modify: `.claude-plugin/plugin.json`, `.codex-plugin/plugin.json`, `.claude-plugin/marketplace.json`, `tests/test_promotion_path_contract.py` (`test_manifests_parse_and_read_the_release_version`), `tests/target-repo-validation.md`, `tests/folder-project-validation.md`, `tests/settings-validation-results.md`, `tests/lifecycle-validation.md`, the spec (a `## Deviations` section, only if something departed from it)

- [ ] **Step 1: Bump the version.** Change the expected version in `test_manifests_parse_and_read_the_release_version` to `0.10.0`, run it to see it fail, then set `0.10.0` in the three manifests (four fields).

- [ ] **Step 2: Run the static checks and record each command with its result.**

```bash
git diff --check main...HEAD
```

```bash
python3 -m json.tool .claude-plugin/plugin.json
```

```bash
python3 -m json.tool .codex-plugin/plugin.json
```

```bash
python3 -m json.tool .claude-plugin/marketplace.json
```

```bash
python3 -m json.tool .agents/plugins/marketplace.json
```

```bash
python3 -m unittest discover -s tests
```

```bash
claude plugin validate .
```

```bash
grep -rn "{{[A-Z_]*}}" templates skills references docs/examples
```

  The last must list only the eight contract placeholders in `templates/issue-tracker.linear.md` and the places that name them, the three folder placeholders in `templates/folder-project.md` and `references/folder-projects.md`, and the existing spine placeholders. Also check that every path a changed file references exists, and that the tracking, home, wayfinding, and spine markers are intact.

- [ ] **Step 3: Run the behavior scenarios in scratch repositories.** For setup and migration, trace both a newly configured repository and an existing one (the spec's "Existing repositories" section is the checklist). Run the README's new scenarios 31 to 35 and the scenario files. Label each result `unit`, `simulated`, or `live`.

- [ ] **Step 4: Complete the validation records.** `tests/target-repo-validation.md` and `tests/folder-project-validation.md` each list: the commands of Step 2 with results; each scenario's outcome; the "Open before building" answers from Task 1; and, explicitly, what still needs a live Linear workspace, the status Action on a real repository, or the other agent's environment. Add the new rows' results to `tests/settings-validation-results.md` and the new lifecycle cases to `tests/lifecycle-validation.md`.

- [ ] **Step 5: Record deviations.** Anything built differently from the spec, and each plan-chosen string from "Global Constraints", goes in a `## Deviations` section at the end of the spec, with the reason. No other part of the spec is edited.

- [ ] **Step 6: Commit**

```bash
git add .claude-plugin .codex-plugin tests docs/specs/2026-11-28-target-repo-and-folder-projects-design.md
git commit -m "chore: release 0.10.0 with target repository resolution and folder projects"
```

- [ ] **Step 7: Push and open the PR against `main` when your human partner approves.** Do not merge or tag. The PR body lists which checks ran and which remain unverified.
