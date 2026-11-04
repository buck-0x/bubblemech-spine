---
name: migrate-linear-tracking
description: "Migrate a repo's existing tracked work into Linear under linear-tracking conventions. Handles three sources, alone or together: a hand-rolled Linear docs/agents/issue-tracker.md (retrofit, wayfinder preserved), superpowers spec/plan files, and mattpocock .scratch ticket files. Inventories first and writes nothing until your human partner approves the manifest. Run when your human partner asks to migrate existing tracking into Linear."
---

# Migrate Linear Tracking

Bring this repo's existing tracked work into Linear under the linear-tracking conventions. Five stages, in order, with a hard read-only boundary before stage 4: no writes to Linear or the repo until the manifest is approved at stage 3.

**Announce at start:** "Using the migrate-linear-tracking skill to migrate this repo's tracked work into Linear."

## 1. Detect

Verify Linear access first via the ladder: Linear MCP tools if present; otherwise GraphQL via curl with `LINEAR_API_KEY` (recipes: `references/graphql.md` at the plugin root, two directories up from this SKILL.md). If neither works, stop and tell your human partner; write nothing.

Probe the repo for all three sources. Read each detected lane's reference (plugin root, two directories up) before inventorying it; multiple detected lanes proceed together under one manifest. Always read `references/migrate-retrofit.md`'s Merge rules as well, even when that lane is not detected: every lane writes the adapter file from them, and the gate items they name must reach the manifest.

| Lane | Signals | Reference |
|---|---|---|
| Retrofit | `docs/agents/issue-tracker.md` naming Linear as the tracker | `references/migrate-retrofit.md` |
| superpowers | `docs/superpowers/specs/` or `docs/superpowers/plans/` (or older `docs/specs/`, `docs/plans/`); `.superpowers/` without `linear.yml` | `references/migrate-superpowers.md` |
| Scratch | ticket files under `.scratch/*/issues/` | `references/migrate-scratch.md` |

If `docs/agents/issue-tracker.md` exists but names GitHub, GitLab, or local files, importing into Linear is a tracker switch: record it as a flagged item for the confirm gate ("this repo currently tracks in <tracker>; migrating re-points it to Linear").

If nothing is detected, say so and suggest `/setup-linear-tracking` instead; there is nothing to migrate.

## 2. Inventory (read-only, both sides)

Build one migration manifest. Nothing is written to Linear or the repo until stage 3 approves it; every proposal below is a proposal, including project creation. Each item names the reference that produces it.

**Contract values, every lane.** These fill the adapter's "Where issues live" line and the wayfinding marker decision, and they reach the gate whatever lanes were detected:

| Item | How inventory gets it |
|---|---|
| Team key and id | Retrofit: the adapter's team, confirmed live per the retrofit reference's Inventory step 1; when the file carries only the key, resolve the id with the team lookup in `references/graphql.md` (read-only). No retrofit lane: list teams via the access ladder and confirm one with your human partner, once, here. When stage 2 is restarted from the gate with a different team, that team is taken as given for every lane; resolve its key and id and ask nothing. |
| Project | Retrofit whose adapter names a live project: that project, listed for confirmation. Retrofit whose project trigger fired (retrofit Inventory step 1): the trigger's proposal, which is reuse of the live project named after the repo, creation of `<repo name>`, or the list of several matches for your human partner to choose from. No retrofit lane: an existing live project on the team named after the repo, or a proposal to create `<repo name>`. |
| GitHub integration | The value an existing adapter records, when it records one. Otherwise (no adapter, or a hand-rolled one that says nothing about it) ask your human partner now (setup step 4's question). |
| Wayfinder | Yes when the adapter has a Wayfinding section. Otherwise ask your human partner whether the repo uses or wants `/wayfinder` (setup step 5's question); this gates the wayfinding-section offer below. |

**Adapter write.** Exactly one of:

- `merge`: a hand-rolled adapter, or no adapter at all, gets the file per the retrofit reference's Merge rules, with the contract values and accepted overrides filled in. Its PR review guidance is a separate proposal; the merged file retains the old section (or its absence) if that proposal is declined.
- `edits`: an already-conformant adapter (retrofit Detection) gets only listed line-level changes, each named in the manifest: the project-line rewrite when the trigger fired, accepted near-miss overrides added to the Triage labels section, the `<!-- SPINE-SECTION` marker addition when the file has neither a `## Spine` section nor the marker (never the section itself: ratifying a spine is `setup-spine`'s job), the wayfinding-section insertion at the `WAYFINDING-SECTION` marker when that flagged offer is approved, the lifecycle introduction / Needs Human / escalation-text replacements, the framework-binding edits, the to-spec binding edits, and the separate PR review section edit described in the retrofit reference. Preserve custom wording unless its replacement is explicitly approved.
- `no change`: a conformant adapter with nothing to edit.

**Completion scope, every lane.** Inventory the adapter's `## Completion scope and release stages` section per the retrofit reference (absent: propose the inert `off` section as its own item; present and `off`: ask once whether to turn it on; present and `on`: `no change`). When your human partner wants release tracking on, add the `on` line rewrite, each stage mapping, the label, the owner and authorization values, and per-issue opt-ins (label plus evidence block) for the open issues they name as separate items, and read the team's auto-close and PR automation settings read-only so the manifest can list the exact team-setting changes a human must make. The manifest never proposes renaming a status, relabeling a closed issue, moving an issue between stages, or changing automation.

**Tracking pointer, every lane.** Read `references/install-tracking-pointer.md` and `AGENTS.md` when present. Add a separate manifest item for the exact create/append/replace diff, or `no change` when current. Flag malformed markers or conflicting instructions for resolution. Preserve unrelated text and any spine excerpt. This item is independent of the adapter write, so a conformant contract can still receive the pointer.

**Spine merge gate, when a spine exists.** Read `references/fundamentals.md`, "Spine merge gate", and establish the repository's GitHub plan/deployment. Establish the entry branch: the first row of the contract's Promotion path table, or the remote's default branch (`git ls-remote --symref <remote> HEAD`) when the contract has no such section. Compare `.github/scripts/validate-spine.py` and `.github/workflows/spine-merge-queue.yml` with the plugin templates. Add separate manifest items for each missing file's exact creation or each differing file's proposed replacement. Flag a custom validator or workflow for individual approval; never overwrite it through the adapter approval. If both match, list `no change`. Report the applicable branch-rule activation on the entry branch (required PRs, blocked direct pushes, the required `validate-spine` check, and the queue or strict-checks rule) as a separate administrator step, adding the required check and that rule on the entry branch when it is not the default: a required queue only for GitHub Enterprise, strict up-to-date PR checks otherwise, honoring an existing required queue. A workflow file alone does not make serialization active.

Independently inspect the installed `## Spine` section, including in conformant adapters. If it still requires a queue on every GitHub plan, propose the current `templates/spine-section.linear.md` merge-gate wording as a separate exact adapter edit, preserving custom requirements and all other section text. This edit is independent of the adapter merge and gate-file approvals. A decline preserves the old wording and reports `SYNC-TODO: spine merge-gate guidance not upgraded`; do not claim the installed contract was upgraded or silently override its retained queue requirement.

**Retrofit, when detected:** config validation results (stale entries flagged); proposed near-miss mappings for existing states and labels; the repo-reachable candidate issue set with one or two exact proposed changes per open issue (the `agent` label; set project where the issue has none); the `in archived project, left in place` list (retrofit Inventory step 3); the closed-issue count with opt-in (retrofit Inventory step 4); a yes applies the same two changes, `agent` label and set project where the issue has none, to every closed candidate, and nothing else.

**Imports, when detected:** each feature or plan found, its open and completed item counts (or `completion unknown`, per the superpowers reference's Completion rules), the proposed Linear structure (parents, sub-issues, `blocks` edges), and cycle-check results. Fully completed plans additionally carry a proposed retirement (spec archived as a Linear Document, ledger row in `docs/agents/design-history.md`, spec and plan files deleted), listed as its own opt-in item that names its reconciliation tier, `reconciled` or `not reconciled`, per the superpowers reference's "Reconciliation tiers at retirement". When `docs/agents/spine.md` exists, the same item carries a second opt-in, "amend spine", defaulting to yes for the `reconciled` tier and no for `not reconciled`. Candidates matched against the team's existing issues by title or provenance line are listed as "annotate source, link, do not create"; already-migrated items (either marker present) as "skipped".

**Flagged items, each its own gate line** (retrofit Merge rules): replacing an explicit MCP-only or "do not fall back" rule with the access ladder (it may encode a deliberate no-API-keys policy); any tracker switch (retrofit Detection, third bullet); replacing a repository-specific to-spec rule that pastes in-flight specs into issues or Documents (retrofit Detection, to-spec binding bullet); offering `templates/wayfinding-section.linear.md` at the marker when the adapter has no Wayfinding section and Wayfinder is yes; a hand-rolled spine section preserved for later reconciliation; overwriting a `docs/agents/linear-graphql.md` that differs from the plugin copy.

Group large manifests by feature or plan with counts; offer drill-down before asking for approval.

## 3. Confirm

Present the manifest and let your human partner decide each line:

- Contract values: approve the team or name a different one (a different team restarts stage 2, because candidates, labels, states, and projects are team-scoped; the team is not asked about again otherwise); approve the project as listed, pick one of several matches, approve the creation, or substitute any existing project id. The run cannot proceed without an approved project, meaning an existing id or an approved creation. GitHub integration and Wayfinder stand as recorded unless changed here.
- Adapter write: approve the `merge`, or each listed edit, including PR review guidance independently. Preserve existing review policy; carry any declined review-guidance `SYNC-TODO` into the report.
- Completion scope: approve the "completion scope text" edit set, each stage mapping, the label, each per-issue opt-in, and, for each plan imported in this run, whether its parent is release scope, separately; a declined edit set follows the retrofit reference's decline rule, and a declined issue or plan is untouched.
- Tracking pointer: approve the exact `AGENTS.md` change or decline it; a decline leaves the file untouched and produces the reference's `SYNC-TODO`.
- Spine merge gate: approve or decline each validator/workflow file diff and the installed Spine section's merge-gate wording separately. A decline preserves the existing file or wording; carry the guidance `SYNC-TODO` into the report. Serialization remains inactive until a compatible required gate is verified.
- Per feature or plan: import scope (open only; open plus completed; everything). For a plan listed `completion unknown`, first record whether it is open or complete; its counts, scope, and any retirement item follow that answer.
- Per fully completed plan: retirement (reconcile the spec's Deviations section at the stated tier, archive spec, delete files, ledger row); never bundled into import scope, always its own yes/no. A yes requires that plan's import scope to include its completed items, because retirement runs against the plan's parent issue; if the scope excludes them, say so and take the retirement as declined. File deletion happens only through this approval. When the repo has a spine, the item's "amend spine" opt-in is confirmed alongside it.
- Per issue: each retrofit backfill change.
- Flagged items: each individually, never auto-approved.

Record exactly what was approved; stage 4 applies that and nothing more.

## 4. Execute

Before the first write, run `git status --porcelain`. If it prints anything, warn your human partner and wait for a go-ahead: unrelated uncommitted work would otherwise be indistinguishable from this run's. Then, in order:

1. **Provision.** The project first: confirm the approved project exists, or create it when creation was approved (MCP `save_project`, or the `projectCreate` recipe). If that fails, stop the run here: write no file, import nothing, backfill nothing, and report why; a project is required for everything that follows. Then labels and the Needs Human state per `skills/setup-linear-tracking/SKILL.md` step 3 (sibling skill, one directory up), honoring the approved near-miss mappings: create nothing that has a mapping. Then, only when release tracking was approved on, the approved stage states and the scope label per setup step 5a; apply approved per-issue opt-ins additively after re-reading each issue: skip and report any issue now completed or canceled; otherwise add the label, and append the `## Release evidence` block for the issue's stated target only when the description has none. Setup's step 1 is not rerun (Detect already verified access); steps 2, 4, and 5 are not run; the approved manifest already holds their values. Label and state failures stay non-fatal.
2. **Write the go-forward config.** Apply the approved adapter write: `merge` per the retrofit reference's Merge rules, `edits` line by line with nothing else touched, `no change` writes nothing to the adapter. Apply the separately approved completion-scope section edits (section insertion, `on` rewrite, mapping table and values), if any, and the separately approved Spine-section wording edit, if any, and install only the separately approved spine merge gate files at their exact `.github/` paths. Defer the approved tracking-pointer write until step 5, after any retirement spine amendments, which require clean `AGENTS.md`. `docs/agents/linear-graphql.md`: copy the plugin's `references/graphql.md` when the file is missing; overwrite it when the refresh was approved; otherwise leave it and carry the declined-refresh `SYNC-TODO` (retrofit Merge rules, last bullet) to the report. superpowers-only repos get this same adapter file (no superpowers skill reads a Linear config natively; see the superpowers reference); nothing emits a `.superpowers/linear.yml`. If this run installed a gate or changed merge-gate wording needed by an approved retirement spine amendment, first commit the approved config and gate files using step 5's exact-path staging rules, get that commit onto the entry branch, verify the applicable merge gate, then resume the approved migration from the manifest before that retirement; do not reconcile or archive its spec yet.
3. **Import** approved items per lane rules: issues created in the configured project, in dependency order (blockers first), with native `blocks` relations, the `agent` label plus the mapped triage label where the lane's Mapping table defines one (the scratch lane's Status role; superpowers items carry none), and self-assignment (assignment failure is non-fatal; note it in the report). When release tracking is on after this run, a parent approved as release scope at the gate follows the contract's publishing rule instead: the scope label, a `## Release evidence` block for its target, and the release owner (or unassigned) in place of self-assignment. Annotate each source item immediately after its issue is created, using `> Migrated: <IDENTIFIER>`; never batch annotations. In-flight specs stay in the repo, linked by permalink from their parent issues; opted-in completed items are created directly in Done. Approved retirements then run per the adapter's "Retiring specs and plans" section: reconciliation commit first (the spec file alone, at the approved tier), then the spine amendment when separately opted in (`amend-spine`, trigger `plan retired: <parent ID>`; at the `not reconciled` tier its log entry's only bullet is `Not reconciled: migrated plan, no evidence.` and no statements change). Record the reconciliation commit and pause that retirement until the spine PR merges. On resumption, check for the existing reconciliation commit and merged spine-log entry before doing either step again; create the Document, ledger row, and file deletions only after the merge. If the gate files are newly installed but not yet active on the entry branch, commit them in step 5 and pause before starting that retirement's reconciliation. A declined spine amendment follows its separately approved retirement scope without silently authorizing a spine write.
4. **Backfill** retrofit changes per the retrofit reference's Backfill rules: re-read each issue immediately before writing; apply only what was approved; additive only.
5. **Install the pointer, then commit.** Apply only the approved tracking-pointer change per `references/install-tracking-pointer.md` now, rereading `AGENTS.md` and recomputing the proposed diff after any spine amendment; preserve the current spine excerpt and unrelated instructions. Review a changed proposal before applying it. Commit the repo changes (config files, approved AGENTS.md pointer, annotations, ledger rows, deletions) as their own commit. When the run wrote, annotated, and deleted nothing (a re-run with nothing to do), skip this step and say so in the report. If a written file also contains preexisting changes, stage only this run's approved hunks; a dirty-tree go-ahead does not authorize committing unrelated edits. Review the staged diff before committing and keep unrelated pre-staged changes out of this commit without discarding them. For otherwise clean files, stage only the files this skill wrote, annotated, or deleted, each by exact path; never use `git add -u` or directory-wide adds, which would sweep unrelated work into the commit or miss new files:

```bash
git add docs/agents/issue-tracker.md docs/agents/linear-graphql.md docs/agents/design-history.md
git add .github/scripts/validate-spine.py .github/workflows/spine-merge-queue.yml # only approved gate files
git add AGENTS.md # clean-file case only; otherwise stage only the approved pointer hunk
git add <each source file you annotated or deleted, by exact path>
git commit -m "chore: migrate existing tracking into Linear"
```

(Keep whichever of the first line's paths the run actually wrote; drop the ones it did not. Skip any annotated file git ignores, checked with `git check-ignore -q <path>`: `.scratch/` usually is, the annotation still lives in the file, and the scratch reference's untracked provenance form records it. Never `git add -f`.)

6. **Point at the spine.** If the repo has no `docs/agents/spine.md`, tell your human partner that `/setup-spine` is available now that the tracker contract is in place; it is not model-invocable, so they run it. If it has one whose header reads `Linear project: none`, offer to run `amend-spine` with trigger `human request` and the single change `header Linear project <url>` (the URL of the project the written adapter names: the one provisioned in step 1, or the already configured one when the header reads `none` only because Linear was unreachable at ratification); that run fills the header and makes the project-description back-link offer itself. Declined, or Linear unreachable: add `SYNC-TODO: fill Linear project URL in spine header` to your report. Never run `amend-spine` unasked, and never edit the spine directly.

## 5. Report

Summarize what landed, with Linear links per created or changed item. Anything that could not land gets a `SYNC-TODO:` line so it is uploaded when access returns; Linear becoming unreachable mid-execute means stop, report what landed, and rely on the markers to make the re-run resume cleanly. Project creation or reuse failing is fatal: report it as the reason the run stopped before any write. Note non-fatal issues (assignment failures, label or state provisioning steps that needed admin permissions) plainly, and name every issue in the manifest's `in archived project, left in place` list. A declined `docs/agents/linear-graphql.md` refresh is reported as its `SYNC-TODO` line (retrofit Merge rules, last bullet). A declined to-spec section is reported as `SYNC-TODO: to-spec binding not installed` (retrofit Detection, to-spec binding bullet).
For a repository with a spine, state the GitHub plan/deployment and whether the applicable "Spine merge gate" is active: validator/workflow on the entry branch, PRs required, direct pushes blocked, `validate-spine` required, and either a required queue on GitHub Enterprise or strict up-to-date PR checks on other plans (or their existing required queue). If any applicable part is missing or unverified, report serialization inactive and name the pending activation step; absence of a queue alone does not block non-Enterprise repositories. Report any declined Spine-section guidance upgrade and any declined completion-scope section. When release tracking was turned on, list the team settings a human still has to change (auto-close, automation events landing in stage statuses) as exact settings paths. Name any retirement paused for an unmerged spine PR so the next run can resume it from the reconciliation commit and merged log entry.

## Common Mistakes

| Mistake | Instead |
|---|---|
| Writing to Linear or the repo before the confirm gate | Inventory and confirm first; the boundary is hard |
| Sweeping the whole team for retrofit candidates | Repo-reachable candidates only |
| Rewriting or renaming wayfinder labels | Additive only; wayfinder vocabulary is live |
| Batching source annotations at the end of the run | Annotate immediately after each creation |
| Trusting the old adapter's config values | Validate against live Linear at inventory |
| Creating labels or states the team nearly has | Propose mappings; record accepted ones as overrides |
| Auto-merging away an explicit MCP-only rule | Flag it at the confirm gate; it may be policy |
| Guessing edge direction from "Blocked by" lists | The blocker blocks the blocked issue; cycle-check first |
| Turning release tracking on by relabeling or moving existing issues | Per-issue opt-in on open parents only; stages advance only with evidence |
