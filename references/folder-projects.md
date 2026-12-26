# Folder projects

Read before creating an issue, sub-issue, map, or Document for a repository that tracks a `linear-project.md`, and from setup, migration, orientation, and the audit where they cite a section. A repository has one home project, named in its contract. A folder may name one more project of the same team as the place its new work is created. "This repository's projects" means the home project plus every folder project. Every path and command here is run against the target (`references/target-repo.md`).

## The folder file

A folder file is a file named `linear-project.md` at the root of a folder, tracked by Git in the work tree, whose first non-blank line is the heading `# Linear project for this folder`. It says that new work for that folder is created in the project it names.

- **Tracked is the one test everywhere.** Sessions, orientation, the audit, and the status Action all list the files with `git ls-files ':(glob)**/linear-project.md'`, so a staged file counts and an untracked one does not.
- **Presence with the heading is the flag.** A file of that name without the heading is somebody else's file: sessions and the status Action ignore it, and the audit lists it.
- **The file is thin.** It holds the project's name and id and the shared line, nothing else. The team, labels, states, GitHub integration, promotion path, release settings, review policy, and access rules come from the repository's one contract. A folder never has a contract of its own.
- **Same team only.** A folder project is one of the contract team's projects, on the same team as the home project. A project on another team is not a folder project: its issues fall under the lifecycle skill's other-team question, and the audit fails a folder file that names one.
- **A folder file is for creating; `Also works issues from` is for working.** A folder whose work is only taken from another project, with nothing created there by this repository, needs the contract's extras line and no file. A project is one or the other: the audit warns when a folder project is also listed as an extra.
- **The file needs the contract's routing paragraph**, which opens `**Which project a new item goes to.**`. A folder file under a contract without that lead is a half-installed set: skills outside this plugin read only the contract, look parents up in the home project, and can publish a second parent for one that sits in the folder project. This plugin's skills still follow the file. Say what is missing, report `SYNC-TODO: folder project text not installed`, and suggest `migrate-linear-tracking`.

## Which copy applies

A session reads the folder files tracked in the work tree it changes, as it reads the contract, once per work tree. The status Action reads the ones in its checkout, which is the entry branch. A work tree can be behind the entry branch, and two rules cover most of it.

**A to-spec parent and everything under it are safe.** The parent is found by its permalink and its children follow it wherever it sits, so a work tree without the folder file neither publishes a second parent nor misplaces that parent's tickets or its retired-spec Document.

**The stale-copy check.** Before creating top-level work, a map, or a sub-issue under a parent that is not a to-spec parent, compare the folder files with the entry branch's remote-tracking ref when the work tree has one: `git -c core.quotePath=false diff --no-renames --name-status <remote>/<entry branch> -- ':(glob)**/linear-project.md'`. It is one local read with no fetch. `--no-renames` makes a folder file removed in one place and added in another print as a `D` line and an `A` line, and `core.quotePath=false` prints a path with non-ASCII characters as Git stores it, so the path can be passed to the next command. A path that still prints inside double quotes holds a quote, a backslash, or a control character, which Git escapes whatever the setting, and cannot be passed on as printed. `<remote>` is the remote this repository's PRs are opened against, by its URL: usually `origin`, and the upstream one in a clone of a fork. A repository with no remote has no check; when several remotes fit, or none of those present does, ask which, once per work tree. The entry branch is the first row of the contract's Promotion path; for a contract without that section it is the remote's default branch as the local `refs/remotes/<remote>/HEAD` names it, and with neither there is no check.

| Line | Meaning | What to do |
|---|---|---|
| `D` | on the entry branch, missing here | This copy may be behind: say so and ask which project applies. |
| `M` | differs from the entry branch | The same. |
| `A` | here, not on the entry branch | Run `git log --oneline -1 --full-history HEAD..<remote>/<entry branch> -- <path>`, which reads only the commits the entry branch has that this work tree's commit lacks. No output: this branch adds the file, as setup's or migration's own branch does for every folder file before it lands, or adds back one removed before the branch was cut; it applies as written and no question is asked. A commit: the entry branch has since removed it, so this copy may be behind: say so and ask which project applies. A path that printed inside double quotes, or a history check that fails (a `HEAD` with no commit yet), is read as a commit: ask. |

**When nobody is there to answer.** What happens depends on whether a line that asks bears on the item. It bears on top-level work when its folder holds one of the paths the work will change, or when the work names no paths (always the case for a map). It bears on a sub-issue when it is a `D` line and the parent's project is not one of this work tree's projects. An item a line bears on is created in the home project, with `SYNC-TODO: confirm project for <ID>` in the report, as for mixed paths under "Where a new item is created". Any other item is created where the rules give, and nothing is reported. For the remote, run the check against each remote that has the entry branch's ref and take a line from any of them as raised.

What remains is a work tree that is behind and has no such ref, whose ref is itself old, or whose shallow history cannot show the commit that removed a file. There a sub-issue under a parent that is not a to-spec parent lands in the home project, still under its parent, and the live-map search can miss a map that sits in the folder project, so a second map can be charted. Both results are visible in Linear, and a person repairs them by moving or canceling one issue. Until a hand-added file reaches the entry branch, sessions on its branch create in the folder project while the status Action does not list that project yet; orientation and the audit report both directions. One false question also remains: a branch that adds a removed file back is asked about when the entry branch later merges an older branch that still carried it, and the answer is that the file applies.

## The project for a path

List the target's tracked folder files once per work tree. The file whose folder is the longest prefix of the path gives the project; none means the home project. A path not created yet is placed by its nearest existing ancestor.

- **The list never crosses into another repository.** Git does not list a submodule's or a nested clone's files, so a `linear-project.md` inside one belongs to that target.
- **Several folders may name the same project.** A folder file that names the home project is redundant and means the home project.
- **Shared is decided per project id:** `yes` when any line for that id says `yes`, the contract's for the home project or any folder file's.
- **A session checks only what the file itself shows.** Whether the project is on the team or archived is the audit's question. A create that Linear rejects because of the project is reported and asked about; it never falls back to the home project silently.

## Invalid files

Among the tracked files that carry the heading, three kinds are invalid:

| Invalid file | Rule | The status Action's reason |
|---|---|---|
| One at the target root | It is invalid and nests nothing: it is not an outer folder for the next rule. | `at the repository root` |
| One beneath another folder file's folder | The inner file is invalid and the outer stands. Nesting is judged against every other file with the heading, usable or not. | `nested under <path>` |
| One whose Project line does not parse, or holds placeholder values | Nothing is read from it. | `no project line`, `placeholder values` |

A session about to create work under an invalid file's folder reports the file and asks which project applies. Work elsewhere in the repository, and every existing issue, is unaffected. The status Action records `folder project ignored: <path> (<reason>)` as a failure, moves every other issue as usual, and exits 1; the audit reports `FAIL`.

## Where a new item is created

The project is always passed explicitly at creation.

- **An existing issue keeps its project.** Linear holds it. Nothing is inferred from the files a change touches, and no issue is moved on an inference.
- **Children follow their parent when the parent is this repository's.** A sub-issue, a `to-tickets` ticket, and a wayfinder child are created in the parent's or map's project when that is one of this repository's projects, or when the parent is this repository's to-spec parent, wherever it sits: one a person moved to another project, or one in a folder project this work tree has no file for. The approved plan may name another of this repository's projects for one ticket. Under any other parent in any other project (another repository's parent in an `Also works issues from` project) they go to the home project. The exception is a ticket that lands in another repository, which takes the project that repository's rules give, as `references/cross-repo.md` says.
- **New top-level work** (a to-spec parent, a standalone ticket, a map) in a repository with no folder file, and no line from the stale-copy check, goes to the home project with no question. Otherwise take the first that applies:
    1. the project your human partner names, by project or by folder;
    2. the project of the paths the work will change, as the request, spec, or plan names them. The spec file's own path and other tracking files (`docs/specs/`, `docs/plans/`, `docs/agents/`) do not count. All paths under folders of one project: that project. All outside every folder: the home project;
    3. mixed paths, or none (always the case for a map): one question before the write. When nobody is there to answer, create in the home project and report `SYNC-TODO: confirm project for <ID>`. Your human partner's answer clears the line: keep the issue where it is, or have it moved by its ID.
- **The working directory is evidence, never authority.** A session started in `ui/` and asked for an API fix creates in the home project.
- **A retired-spec Document** is created in its parent issue's project under the children's test: one of this repository's projects, or wherever this repository's to-spec parent sits; otherwise the home project. The ledger row still goes to the repository-wide `docs/agents/design-history.md`.
- **A fallback file** records the intended project as a `Project: <name> (id <id>)` line. Whoever replays the file reads it. The replay creates there when the id is still one of this repository's projects, and asks otherwise.

**A to-spec parent is identified by its permalink, not by its project:** an issue on the configured team with the `agent` label, no `Migrated from` line, and a `Spec:` permalink naming this repository. The spec-parent lookup searches the team for the spec path, without regard to case, reads every page of results whichever tool runs it, and keeps the issues whose permalink names this repository. When the names differ only because the repository was renamed, transferred, or cloned from a fork, ask; otherwise a miss means the spec was never published.

**Changes do not follow folders.** A PR for a folder-project issue may edit shared code, and a home-project issue may edit the folder. Nothing checks a PR's paths against its issue's project, and no issue is split because a change touched two folders.

## Shared projects

The contract's "Where issues live" and each folder file carry `Shared with other repositories: yes` or `no`. `yes` is read without regard to case, with or without backticks. An absent line, or any other value, reads as `no`. The line is your human partner's statement: nothing is stored per issue, no list of the other repositories is kept, and no other repository is read. In a project marked `yes`:

**Orientation.** An issue that carries a readable `Lands in:` line is tied to the repository the line names, and its parent's `Spec:` permalink ties it to nothing (`references/cross-repo.md`, "Whose issue it is"). Otherwise an In Progress or Needs Human issue is tied to this repository when any of these holds:

1. its description, or its parent's, carries a `Spec:` permalink naming this repository;
2. Linear lists a PR attachment on it whose URL is under `https://github.com/<owner>/<name>/pull/`, in any state;
3. it carries this repository's path record.

The assignee ties nothing: agents self-assign to the signed-in Linear user, so one developer working two repositories in a shared project would have every claim tied. Without the GitHub integration there are no PR attachments, and the other two decide.

- **Work here still ties.** The second and third tests tie an issue to this repository whatever its line says, since they are evidence of work here; orientation then queues `lands in <repository>, worked here: <ID>`.
- **An unreadable line.** Two `Lands in:` lines on one issue, or a line that does not parse, read as no line; orientation queues `lands-in line unreadable: <ID>`.
- **Awaiting placement.** A line ending `(awaiting placement)` ties the ticket to nothing, in a project with any shared mark, so the ticket is tied by the tests above and its parent's permalink gives the lead. Orientation queues `ticket awaiting placement: <ID>` in two repositories, each for an issue in one of its own projects: the lead, and the repository the line names once the ticket sits in one of its projects. A third repository that shares the project queues nothing.
- **In a project marked `no`,** an open issue whose line names another repository queues `shared line may be wrong: <project>`, and the audit warns. It has two causes: another repository's work sits in a project that claims to have none (a member's ticket placed, correctly, in a project the lead and the member both own included, where the shared line is what is wrong), or a ticket whose line was changed when its work moved was left in this project, where the ticket is what is wrong.

- **Claim check:** a tied issue with no matching branch here keeps `claimed, no branch` and its warning. An untied one reads `claimed, no branch here`: no warning, and left out of the offer to confirm whether those sessions are still live. `possibly stale` and `branch without claim` are unchanged, and release-scope issues stay outside the claim check.
- **The limit:** a claim made in this repository on an issue with no spec parent and no PR yet also reads `claimed, no branch here`, because nothing on the issue names a repository. The row is still printed; the warning is lost.
- **Briefing:** one line under the title names the shared projects and says their rows may be another repository's work. Open parents whose `Spec:` permalink names another repository are left out; maps are listed, since nothing ties a map to a repository. The briefing's `## Led elsewhere`, `## Waiting on`, and `## Others wait on` sections count an issue in a shared project as this repository's only when this test ties it here (`skills/orient-spine/SKILL.md`).

**Status Action.**

- **Approved parents.** An approved parent (one a person set to a path status, with sub-issues and no PR of its own) is followed only when the run sees this repository in its work: a sub-issue's PR of this repository that Linear attaches to the parent (`Part of`), an open or merged evidence PR of this repository for one of its implementation-scope sub-issues in the run's listing, or the parent or a sub-issue among the issues carrying this repository's path record. Otherwise the parent is neither followed nor reported. This repository's to-spec parents are followed wherever they sit, shared or not.
- **The limit:** sub-issues whose PRs here all merged before the listing's start, with nothing attached to the parent and no record, do not tie it, and nothing says so. The parent stays at its path status with its sub-issues finished, and a person sets the status.
- **`spec in another repository`** is printed at collection only when one of the parent's sub-issues merged through a PR here. The same line on a followed approved parent is unchanged.
- **Ready for Dev is not narrowed.** It runs over every release-scope issue in this repository's projects, so another repository's release-scope issue is evaluated with this repository's stage mapping and merged-status list. Repositories that share a project should keep those the same.

**Wayfinding.** Finding a live map searches this repository's projects, and a map found in a shared project is confirmed with your human partner before it is worked, even when it is the only one.

**Migration's map sweep** keeps a map in a shared project only when its identifier appears in this repository's files or branches, and lists the rest for opt-in.

**Spine back-link.** One format for every project, shared or not: `Project spine (<owner>/<name>): <link>`, so two repositories' lines can sit in one description. An old `Project spine: <link>` line whose link is this repository's counts as present and is not rewritten. One whose link is another repository's is left alone and the new line is appended. The spine stays one per repository, and the back-link goes on the home project only.

## Rendering the file

Source: `templates/folder-project.md` at the plugin root, copied to `<folder>/linear-project.md`. Setup offers folder projects and never infers them; migration adds one when your human partner asks.

1. **Confirm the folder:** an existing directory inside the target, not its root, not inside another repository (a submodule or a nested clone), and not nested with another folder project, above or below.
2. **Confirm the project:** one of the contract team's live projects, found by listing them or created with approval. Ask whether other repositories also use it.
3. **Render** the three placeholders, and no others: `{{FOLDER_PROJECT_NAME}}` and `{{FOLDER_PROJECT_ID}}` from Linear's reply, `{{FOLDER_PROJECT_SHARED}}` as `yes` or `no`. A rendered file holds no `{{`.
4. **Land it with the contract:** staged with the contract, on the entry branch first, then on the default branch in the same contract-only PR (the contract, the workflow file, any folder file, and the lease script when the contract has the Coordination section, nothing else). A hotfix work tree cut from the default branch would otherwise lack the file until the first promotion.

Removing a folder project is deleting the file. Its issues stay put, its to-spec parents stay this repository's, and migration offers to add the project to `Also works issues from`.
