# Linear Tracking Fundamentals

Framework-agnostic invariants for agent skill frameworks that track work in Linear. Every framework binding (a template or skill that adapts a specific framework) must honor the principle and ten invariants below.

## Source-of-truth principle

Linear is the source of truth for what work exists and where it stands. The repo holds code; Linear holds work items, their status, and long-form work documents. Link between them; never duplicate content. A work item links to the PR and to any spec document; the PR description remains the authoritative changelog.

Links from Linear into the repo must outlive the branch they were written on. A **permalink** is a commit-pinned URL (GitHub's `y` shortcut: `.../blob/<sha>/<path>`); use it when the content at a point in time matters, such as a spec or a ledger row. Use the path on the entry branch (the first row of the contract's promotion path; the remote's default branch when the contract has no such section) when the current content matters, such as a contract or a README section. Never link to a feature branch: it is deleted when its PR merges and every such link dies (a `blob/feature/...` URL in an issue description is the failure this rule exists for). Content that exists only on an unmerged branch is linked through its PR, which outlives the branch. At completion, rewrite any branch link in the issue's description or completion comment to the entry-branch path or a commit-pinned permalink.

## Config-as-flag

A committed per-repo file records the Linear team, project, and workspace settings that cannot be cheaply discovered (for example: whether the Linear GitHub integration is installed). The project is required: one repo binds to one home project, and a folder may name another project of the same team as a second place to create (`references/folder-projects.md`). The team is derived from the project at setup, migration, and audit time: it is the project's team in Linear, and the file records it so sessions need no lookup. The file's presence activates the integration; agents trust the file instead of probing Linear for these settings. Each framework picks its own file:

- mattpocock-skills: `docs/agents/issue-tracker.md`
- superpowers and other frameworks: also `docs/agents/issue-tracker.md`; the AGENTS.md pointer routes implementation sessions through the framework-neutral lifecycle skill, which reads the adapter

The project is the repo's home for everything the plugin creates (issues, retired-spec Documents, wayfinder maps, the spine back-link), except what a folder project receives or what follows this repository's to-spec parent, while the team is the scope for the issues a session may work, whatever project they sit in. An optional list in the file declares the team's other projects a repo regularly takes work from; it informs orientation and the audit and is never a place to create.

Read the config per repository: the session's own at session start, and any other repository's when work first belongs to it (`references/target-repo.md`). If it is missing, the integration does not apply to that repository: a repository without one is untracked, whatever the session's own repository has.

An explicitly requested `validate-linear-settings` audit is a bounded exception: compare the contract with live settings through read-only GraphQL queries when repository access policy permits, and with the repository property through read-only `gh api` reads. It may use direct GraphQL even when narrower MCP tools are present. Its plugin reference defines the audit's expectations and evidence rules. The audit reports drift and unverifiable settings without editing the contract, provisioning anything, or changing the ordinary lifecycle's trust and access rules.

An optional GitHub repository custom property (default `linear-team`) may supply the default team, and the project, at setup and migration; Linear wins when they disagree, and no work session reads it.

## Entity mapping

| Concept | Linear entity |
|---|---|
| Container work item (feature, epic, parent ticket) | Parent issue |
| Unit of work (task, ticket, tracer-bullet slice) | Sub-issue of the parent, or standalone issue if there is no container; under a parent whose spec lives in another repository, the unit carries one `Lands in:` line naming the repository its change lands in, and is created by that repository's contract (`references/cross-repo.md`) |
| Ordering / dependency edge | `blocks` relation; no relation means parallelizable |
| In-flight long-form document (spec, plan header) | Repo file, linked from issues by permalink, never pasted into them and never copied to a Document while work is in flight; a spec's frozen sections are never edited, and its only mid-flight changes are the header block and the appended `## Deviations` section (adapter template, "Recording deviations"); a session in another repository records a deviation in the spec's own repository |
| Retired spec (the work it specified is complete: its plan's, or its parent issue's when there is no plan) | Linear Document titled `Spec: <feature>`, holding a preface, the frozen spec, and its reconciled `## Deviations` section; created in its parent issue's project when that is the home project or a folder project, or wherever this repository's to-spec parent sits, and otherwise in the home project; indexed by one row in the repo's `docs/agents/design-history.md` ledger whose permalink pins the reconciliation commit; the plan file is deleted, not archived |
| Session or completion report | Comment on the issue |

## Core metadata

- Every agent-created issue gets an `agent` label.
- Agents self-assign to the authenticated Linear user unless config says otherwise.
- **Needs Human**: a custom workflow state (Started category). For an active open issue under the agent's claim, use it when work stops for a specific human answer or approval: blocker, failed verification, review gate, unclear instruction. Pair it with the exact question, reusing an existing comment for the same unresolved question. Preserve completed/canceled issues and other owners' claims when asking what to do next. Ordinary submitted review without a specific question uses the configured review flow; an explicit answer/approval gate takes precedence and uses Needs Human. This state is how stalled work stays visible.
- Trust Linear, not memory: humans move issues too. Re-read an issue's status before acting on it; never cache status across a session boundary.

## No-duplication comments

One comment per work item at completion: what was done, a verification output summary, and commit SHAs. Mid-task chatter stays out of Linear. Checklist progress belongs in the issue description (tick items as steps complete), not in comments.

## Access ladder

Try in order; never silently drop tracking:

1. Linear MCP tools available in the session (tool names contain `Linear` or `linear`): use them.
2. No MCP but the API key variable is set (the variable the contract names on its `API key variable` line, `LINEAR_API_KEY` when it names none, whatever an older ladder wording says): use the GraphQL API via curl. The name is used only when it is a plain environment variable name (`^[A-Za-z_][A-Za-z0-9_]*$`); a malformed line is reported, and an unset variable is reported under its own name. Exact queries and mutations live in the binding's GraphQL reference; read it before the first call.
3. Neither, or Linear unreachable mid-task: tell your human partner, fall back to the framework's file-based tracking for the artifacts, and leave a `SYNC-TODO:` line in your final report so the artifacts get uploaded when access returns.

Work is never blocked on Linear availability.

## GitHub integration rule

When the Linear GitHub integration is installed for the repo (recorded in config), PR magic words drive status for implementation-scope issues: `Fixes <ID>` for each issue the PR completes, `Part of <parent-ID>` for an implementation-scope container, except under a parent with a sub-issue that lands in another repository, where a PR names its own issue only, with no `Related to` for a release-scope parent either, and the parent moves by its sub-issues. In Review comes automatically via PR events. The merge status (the entry step's status of the contract's promotion path; Done in a one-row path) comes from Linear's merge rule or from the status Action, whichever the contract's status driver names. The rule for every route: never set a status ahead of its evidence. A session that sees its PR merge into the entry branch re-reads the issue once; if the expected merge status is missing, it sets that status and adds `Status repaired to <status>: <cause>` to its existing completion summary. A stacked PR merged into a feature branch sets nothing. Later path statuses (promotion and release) belong to the status Action, which reconciles them from Git; a session and the Action never fight, because both move an issue forward only, to the same evidenced step. The one case where a session sets a status without a PR is an implementation-scope container whose binding defines its closing (the tracker contract's to-spec parent): when every implementation-scope child has merged or been canceled, at least one merged, and no PR remains to move it, the binding sets the entry step's status by hand. A release-scope issue is referenced with `Related to <ID>` or through hierarchy alone, because Linear's non-closing words still apply the pre-merge statuses and its automation is per team and target branch, not per issue (see Completion scope). Without the integration, agents set the pre-merge states themselves at each transition and, on a merge into the entry branch, set only the entry step's status; with the status Action installed, the merge status and every later one belong to it whatever the integration setting.

Required automated PR review is part of completion, independently of the Linear GitHub integration setting. Verify review evidence for the current PR revision and dispose of required findings; successful workflow execution alone is not approval. Machine waiting follows the review flow, while a specific human decision uses Needs Human. The lifecycle uses `references/pr-review.md` for discovery, feedback, and repeat-review handling.

## Completion scope

Every issue has one completion scope. **Implementation** (the default) completes when the verified change is merged, reviewed as required, and summarized; source-only, documentation, tooling, and non-deployed work need nothing more. **Release** completes when the promised change is deployed to its final target and accepted there; it is declared by one team label (default `scope:release`; the contract's `Scope label` line names it, and that line's `override:` value is the label unless it reads `none`) and nothing else. Release tracking is opt-in per repository through the contract's "Completion scope and release stages" section; a contract without that section, or with `Release tracking: off`, treats every issue as implementation scope.

Implementation work moves along the contract's **promotion path**: an ordered list of steps (branches, then optionally a release record), each mapped to a status of the team, with a **status driver** (`linear` or `action`) naming who sets merge statuses. A contract without the path section has a one-row path: the repository's default branch, ending at Done. The first step is the **entry step**, the branch feature PRs target. **Merged** means the issue has reached the entry step: its implementation work is finished. **Closed** means it has reached the last step, or was canceled. Neither is a status name. In a one-row path the two coincide. A rule that decides whether dependent work may proceed (a blocker clears, a release-scope issue's Ready for Dev) keys to merged or canceled; retirement of a plan or spec keys to the parent merged and each child merged or canceled; the path's last status keys to closed. Existing text that says Done means the path's last status for implementation work and the ladder's Done for release-scope work.

When release tracking is on, the contract maps suggested stage names (Ready for Dev, Dev Acceptance, Ready for Production, Production Acceptance) to this team's statuses, reusing existing ones where the meaning fits and mapping any subset in order. Every mapped stage is a non-completed category; only acceptance at the issue's release target (production for a full ladder) reaches Done. A release-scope issue records the entry evidence for each stage in its description, and its current stage is the highest evidenced one, which its status is expected to match. Needs Human stays an interruption with a specific question, never a stage.

Release-scope issues never complete through PR events: PRs reference them with a relation word or hierarchy alone, and every stage transition, including Done, is set by a session, a person, or (for Ready for Dev only) the status Action after the evidence is recorded, never by Linear's Git automation, with or without the GitHub integration. A merge is not a deployment, a passing run is not acceptance, and a status is not authority: deployment evidence names the artifact and target, acceptance evidence names who accepted and what was checked, and authorization comes from the named authority. Nothing completes a release-scope parent from its children or children from a parent; the plugin requires Linear's auto-close settings off, reported for a human to change, and completes release work only through this route.

## Project spine

Stable framing lives in the repo; current state is derived from the tracker and never written to a file. A committed `docs/agents/spine.md` holds ID-stable statements (purpose and success, constraints and non-goals, architecture, vocabulary, working agreements) that a session reads before it plans or picks up work; an append-only `docs/agents/spine-log.md` holds the rationale for every change. Statements are never renumbered or deleted; a withdrawn one stays in place marked superseded or withdrawn. Amendments happen only at defined events (spec approval, plan retirement, human request), each as its own commit through one writer. The entry branch is the canonical allocation source (the first row of the contract's promotion path; the remote's default branch, resolved with `git ls-remote --symref <remote> HEAD`, when the contract has no such section): fetch it before assigning IDs or a version, propose a spine-only PR against it, and pass the merge gate below before merge. If that gate is not active, leave the amendment pending. A session that finds the spine wrong mid-work reports a `SPINE-TODO:` line rather than editing. A short generated excerpt in the repo's always-loaded instructions file carries purpose and constraints; the full picture, including what is in flight and which In Progress issues have a live branch behind them, comes from an orientation step that queries the tracker and git each time, and an orientation run may read several repositories that a home repository points at: it derives the same picture for each and writes nothing.

### Spine merge gate

Before setup, migration, or amendment, establish the selected repository's GitHub plan or deployment from repository/account evidence or administrator confirmation. `github.com` alone does not distinguish Enterprise Cloud from other plans; queue availability alone does not prove Enterprise. If unknown, report that uncertainty and request confirmation before declaring the gate active.

The gate applies to the entry branch: the first row of the contract's promotion path, or the remote's default branch (`git ls-remote --symref <remote> HEAD`) when the contract has no such section. In every case, install the validator and workflow on the entry branch, require PRs into it, block direct pushes to it, and require the `validate-spine` check from the `Spine amendment` workflow on it. The workflow file is identical in every repository and skips at run time any PR or queue group whose base is not the entry branch, so a promotion that carries an amendment passes without validation. Then apply the matching rule:

- **GitHub Enterprise (Cloud or Server):** require a merge queue and its successful `merge_group` check.
- **Other GitHub plans:** require branches to be up to date before merging (strict required status checks), so the `pull_request` check validates against the current entry branch. A merge queue is not required by this plugin; honor an existing required queue if the repository already uses one instead.

Verify the applicable branch rules before calling serialization active; an installed workflow alone is insufficient. If required protection or checks are unavailable, leave amendments pending and name the missing setting. Reallocate from the fresh entry branch when another amendment lands first, and wait for the PR to merge before continuing the triggering flow. Never bypass repository rules or fall back to a direct push.

## Coordination

A `## Coordination` section in the tracker contract turns three rules on for every session in that repository: standing authority is read before any question, each declared shared resource is used only under a lease, and each local resource value is derived from the issue number. `coordinate-sessions` adds one dispatcher on top and runs only on request.

Nothing is enforced by a hook, and a missing lease stops only the step that needs the resource. Coordination adds no Linear state, label, or record. The procedures are in `references/coordination.md`. A contract without the section behaves as before.

## Lifecycle skill and activation

`skills/linear-tracking/SKILL.md` implements the framework-neutral lifecycle: start, wait for input, resume, finish, and release-stage advancement. It reads these invariants and the installed tracker contract rather than replacing repository-specific settings, Wayfinding operations, retirement, or spine procedures.

Setup installs `templates/tracking-block.agents.md` in AGENTS.md independently of spine setup. Migration proposes the same block for existing repositories, including ones whose tracker contract is otherwise current. The skill description permits discovery; the pointer explicitly routes implementation sessions to it. A repository that sessions start in to reach other repositories may carry the optional home pointer, `templates/home-block.agents.md`, which routes a session started there to each reached repository's contract; your human partner copies it, and no skill installs it. No mechanism here is a runtime hook or guarantees invocation.

## Escalation criteria

When status transitions, Needs Human handling, or completion comments are skipped, first check that the lifecycle skill is installed and its AGENTS.md pointer is present. For a session that started outside the repository, check the home pointer in the repository it started in as well: the tracking pointer is not in that session's context. Use migration to propose missing pointers or stale adapter guidance. If both are present, capture the missed boundary and improve or test that instruction. A merge, promotion, or release status that is missing or late is the status Action's work: check that it is installed and that its latest scheduled run succeeded. For other skipped boundaries, consider further deterministic tooling only when observed failures persist with the skill loaded.
