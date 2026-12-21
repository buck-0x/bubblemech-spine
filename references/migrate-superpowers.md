# Migration Lane: superpowers File Artifacts

Read when `/migrate-linear-tracking` detects superpowers file-based tracking: `docs/superpowers/specs/`, `docs/superpowers/plans/` (or the older layout `docs/specs/`, `docs/plans/` in repos that predate the superpowers paths), or a `.superpowers/` directory without `linear.yml`; for the older layout, claim this lane only when the files match the plan grammar (`### Task N:` headings with `- [ ]` steps, `N` being any task ID described under Plan below). `.superpowers/` holds only git-ignored scratch (`sdd/` execution workspaces, `brainstorm/` mockups): import nothing from it; its ledgers only inform completion (see Completion rules).

## What the artifacts look like

Checked against superpowers v7.0.2.

- **Spec:** `docs/superpowers/specs/YYYY-MM-DD-<topic>-design.md`; prose. Since v7.0.1 brainstorming writes one for everything it designs: the full design for a project, a short one (a line or two per point) for a small change, both with an Approaches part. A design goes on to a plan only once it is approved, so a spec with no plan (awaiting approval, or abandoned) is normal; see "Spec (no plan)" under Mapping. A quick, clear task, a brainstorm the person opted out of, and a spike leave neither file. Under v7.0.0 small changes were agreed in chat and left neither.
- **Plan:** `docs/superpowers/plans/YYYY-MM-DD-<feature>.md`; a header (Goal, Architecture, Tech Stack, and a `**Spec:**` line naming the spec it implements), then `## Global Constraints` and `## Review Focus` sections, then `### Task N: <name>` sections, each with `**Files:**` and `**Interfaces:**` blocks followed by `- [ ]` checkbox steps. Older plans may lack the Spec line, Review Focus, or Interfaces blocks. `N` is the task's ID: letters and digits, optionally dot-separated, with at least one digit (`3`, `6b`, `2.1`; since v7.0.2 also letter-first IDs such as `A1`). A `Task <ID>` heading counts at any depth, since plans drift between `##` and `###`, but never inside a code fence. Compare IDs as whole, case-sensitive strings everywhere in this lane: `Task 6` is never `Task 6b`, and `Task 1` is never `Task 1.1`; executors matched by prefix before v7.0.2, and this lane never does. One case makes a heading part of another task: a deeper heading whose ID extends its enclosing task's with a letter or dot (`#### Task 7a` under `### Task 7`, or `### Task 1.1` under `## Task 1`) is a nested sub-task. It gets no sub-issue of its own: its heading, blocks, and steps stay inside the enclosing task's sub-issue in file order, and its checkboxes count as that task's. Every other `Task <ID>` heading is its own task, including `### Task 7a` at the same level as `### Task 7`.
- **Execution ledger:** `.superpowers/sdd/<plan-basename>/progress.md` (the directory name gains a suffix when two plans share a basename), git-ignored. It sits in the working tree the plan was executed in, which is often a linked worktree rather than the checkout holding the plan, so inventory looks in this checkout and in every linked worktree (`git worktree list`, read-only). Its first line names the plan file by the path the executor was given, which may be absolute or point into another checkout of this repository; match it to a plan by repo-relative path. Each finished task adds a `Task N: complete` line with its commit range and a result: the test result under Native, `review clean` or a parked count under subagent-driven. Both superpowers executors (subagent-driven and Native) write it and never tick the plan's checkboxes, and both delete the workspace once the plan's final review is clean.
- **Not this lane's:** the adapter's "Publishing specs (to-spec)" section also writes specs to `docs/specs/`. A spec linked from a to-spec parent, as that section defines it (`agent` label, a `Spec:` permalink line into this repository's `docs/specs/`, no `Migrated from` provenance line), is already tracked by that issue. Never import, pair, or retire it through this lane; list it in the manifest as `to-spec spec, tracked by <IDENTIFIER>`. Inventory finds these with the same team-issue path search dedup uses. An issue that does carry the provenance line is this lane's own earlier import, handled by dedup.

## Mapping

| Artifact | Linear entity |
|---|---|
| Plan (one feature) | Parent issue; description = plan header (through `## Global Constraints` and `## Review Focus` when present) plus a repo permalink to the spec file, the one named by the plan's `**Spec:**` line when present |
| Plan task | Sub-issue titled `Task N: <name>`; description = that task's `**Files:**` and `**Interfaces:**` blocks when present, then its steps as a markdown checklist, then each nested sub-task's heading, blocks, and steps in file order |
| Task ordering | `blocks` relations following the plan's task order (each task blocks the next one in the file, whatever its ID) unless the plan marks tasks as parallelizable |
| Spec (its plan has open work) | Stays in the repo; the parent issue links a repo permalink. No Document is created for an in-flight spec |
| Spec (its plan is fully complete) | Retired per the adapter's "Retiring specs and plans" section: `## Deviations` reconciled and committed at the tier named in the manifest (below), Linear Document titled `Spec: <feature>`, ledger row, files deleted; opt-in at the confirm gate |
| Spec (no plan) | A spec that no plan's `**Spec:**` line names, and that no plan lacking that line pairs with, is listed in the manifest as `spec without plan`. Never import it, retire it, or attach it to another plan's parent issue; the file stays in place |
| Every created issue (parent or sub-issue) | Created in the project the routing rule gives (`references/folder-projects.md`, "Where a new item is created"), passed as `projectId` and named in the manifest; a project is required. The parent is new top-level work: the project your human partner names; otherwise the paths the plan's `**Files:**` blocks name (the spec and plan files and other tracking files under `docs/specs/`, `docs/plans/`, and `docs/agents/` do not count; all under folders of one project: that project; all outside every folder: the home project); otherwise, mixed or none, one question at the confirm gate. A repository with no folder file proposes the home project, with no question. Sub-issues follow their parent's project; one your human partner places in another of this repository's projects is named as departing from its parent's in the manifest |

## Completion rules

- A plan task counts as completed when every one of its checkboxes is ticked, or when this plan's execution ledger (the one whose first line names this plan file, matched by repo-relative path) has a `Task N: complete` line for it; a ledger naming another plan is ignored. A task's own ledger line covers its nested sub-tasks. A ledger line that names a nested sub-task ticks only that sub-task's boxes, and the every-box rule then decides its enclosing task. A completed task's sub-issue description has every box ticked. Any other task imports as open, with its already-ticked boxes pre-ticked in the sub-issue description.
- **Completion unknown:** a plan with no ticked box and no execution ledger may be finished (current superpowers deletes that ledger after the final review and never ticks boxes) or never started. List it in the manifest as `completion unknown`; your human partner states at the confirm gate whether it is open or complete. Never infer completion from git history. A plan confirmed complete counts as fully completed below, and its retirement tier follows "Reconciliation tiers at retirement".
- Import scope is chosen per plan at the confirm gate: open work only; open plus completed; everything. Opted-in completed tasks are created directly in the Done state.
- A fully completed plan (every task completed under the rules above, or confirmed complete at the gate) is additionally proposed for **retirement** in the manifest, as its own opt-in line item per plan: archive the spec as a Linear Document, append one row to `docs/agents/design-history.md`, delete the spec and plan files, one commit. Execution order and ledger format follow the adapter template's "Retiring specs and plans" section exactly. Declining retirement leaves both files in place with no spec annotation; the parent issue's provenance line and permalink carry the linkage. During migration, each retired spec's reconciliation edit is committed alone first (`chore: reconcile <feature> spec deviations`, one commit per plan, so the edit is not lost with the deletion, and the ledger permalink pins that SHA; when the pass changed nothing, no commit is made and the permalink pins the last commit that touched the spec); the deletions and ledger rows then ride the single migration commit rather than per-feature retirement commits.

## Reconciliation tiers at retirement

Completed plans found at inventory predate the Deviations rule, and migration creates most sub-issues itself, in Done, with no PR or commit evidence. The manifest names one of two tiers per proposed retirement:

- **reconciled:** every one of this plan's tasks dedup-matched a pre-existing Linear issue, and each carries a PR attachment or a completion comment with commit SHAs; a partial match is `not reconciled`. Run the adapter's full reconciliation pass (frozen-region check, evidence ladder, reconstructed entries, `None recorded` when nothing diverged).
- **not reconciled:** anything else. Append the line `Not reconciled: migrated from file-based tracking without PR or commit linkage; treat the design above as pre-build intent.` to the `## Deviations` section, creating the section if absent and keeping any existing entries. Never write `None recorded` from silence, and never reconstruct deviations from git archaeology.

When the repo has a spine (`docs/agents/spine.md`), the retirement item also carries an "amend spine" opt-in. At the `reconciled` tier it runs the adapter's retirement spine step in full. At the `not reconciled` tier there is no evidence to dispose of, so the amendment changes no statements and its log entry's only bullet is `Not reconciled: migrated plan, no evidence.`; it exists so the log shows the plan was seen.

Either way the section is committed alone before the migration commit, per Completion rules.

## Oversized or asset-laden specs

When a retired spec exceeds 20,000 characters, or references repo-relative assets (images, attachments), the Linear Document holds the preface, a short summary, the full `## Deviations` section verbatim, and a commit-pinned permalink to the file's last version instead of the full body; never a partial copy of the frozen sections. (In-flight specs never get a Document, so this rule only applies at retirement.)

## Go-forward config: the adapter file

superpowers-only repos get `docs/agents/issue-tracker.md` (the same adapter every other lane gets), written from `templates/issue-tracker.linear.md` per the retrofit reference's Merge rules, plus `docs/agents/linear-graphql.md`, written or refreshed per the last of those rules. No superpowers skill reads a Linear config file natively (verified against `obra/superpowers`, 2026-08-28; rechecked at v7.0.2, 2026-11-28), so the adapter file is the go-forward contract for sessions in these repos too; there is no `.superpowers/linear.yml` and nothing must emit one.

Notes:

- If the repo also uses mattpocock-skills, the single adapter file serves both; there is no second config.

## Provenance and annotation

- Every created issue's description ends with the provenance line: `Migrated from <repo-relative path> @ <short-sha>` when the file is committed. superpowers commits specs but can leave a plan uncommitted; such a plan takes the untracked form `Migrated from <repo-relative path> (untracked, YYYY-MM-DD)`. Never write the commit form with an empty or unrelated SHA.
- Annotate sources immediately after each creation, never batched:
  - Parent issue created: add `> Migrated: <IDENTIFIER>` directly under the plan's H1 title.
  - Sub-issue created: add `> Migrated: <IDENTIFIER>` directly under that task's `Task N:` heading, whatever its depth. A nested sub-task's heading gets no annotation.
  - Spec retired (Document created, files deleted): no source annotation is possible; the ledger row plus the issue-side provenance line carry the linkage. Annotate nothing.
  - Spec left in flight: no Document exists; the parent issue's permalink is the only Linear-side reference, and the spec file gets no annotation.
- Dedup at inventory: search the team's issues for the provenance path and for matching titles; hits are proposed as "annotate source, link, do not create".
