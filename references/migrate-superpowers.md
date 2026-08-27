# Migration Lane: superpowers File Artifacts

Read when `/migrate-linear-tracking` detects superpowers file-based tracking: `docs/superpowers/specs/`, `docs/superpowers/plans/` (or the older layout `docs/specs/`, `docs/plans/` in repos that predate the superpowers paths), or a `.superpowers/` directory without `linear.yml`; for the older layout, claim this lane only when the files match the plan grammar (`### Task N:` headings with `- [ ]` steps).

## What the artifacts look like

- **Spec:** `docs/superpowers/specs/YYYY-MM-DD-<topic>-design.md`; long-form prose.
- **Plan:** `docs/superpowers/plans/YYYY-MM-DD-<feature>.md`; a header (Goal, Architecture, Tech Stack, Global Constraints) followed by `### Task N: <name>` sections whose steps are `- [ ]` checkboxes.

## Mapping

| Artifact | Linear entity |
|---|---|
| Plan (one feature) | Parent issue; description = plan header plus a link to the spec Document |
| Plan task | Sub-issue titled `Task N: <name>`; description = that task's steps as a markdown checklist |
| Task ordering | `blocks` relations following task order (Task N blocks Task N+1) unless the plan marks tasks as parallelizable |
| Spec | Linear Document titled `Spec: <feature>` in the repo's project, linked from the parent issue |

## Completion rules

- A plan task counts as completed only when every one of its checkboxes is ticked. A task with any unchecked box imports as open, with its already-ticked boxes pre-ticked in the sub-issue description.
- Import scope is chosen per plan at the confirm gate: open work only; open plus completed; everything. Opted-in completed tasks are created directly in the Done state.

## Oversized or asset-laden specs

When a spec exceeds 20,000 characters, or references repo-relative assets (images, attachments), the Linear Document holds a short summary plus a permalink to the file in the repo instead of the full body. Never paste a partial body.

## Go-forward config: `.superpowers/linear.yml`

superpowers-only repos get the config file superpowers' own `linear-workflow` skill reads, so go-forward tracking activates natively. Emit exactly this schema:

```yaml
team: TEAM_KEY             # Linear team key
project: "project-name"    # this repo's Linear project, name or ID
github_integration: true   # or false; ask the human, do not guess
estimation: none           # the team's estimation setting, read from Linear
```

Notes:

- superpowers requires a project (its spec Documents live in one). Confirm an existing project with the human or create one named after the repo; the `none` sentinel from the mattpocock template does not apply here.
- Read the team's estimation setting from Linear; if it cannot be read, ask the human.
- If the repo also uses mattpocock-skills, write the mattpocock adapter file as well; the two configs coexist, one per framework.

## Provenance and annotation

- Every created issue's description ends with the provenance line: `Migrated from <repo-relative path> @ <short-sha>` (plan and spec files are tracked, so the commit form always applies here).
- Annotate sources immediately after each creation, never batched:
  - Parent issue created: add `> Migrated: <IDENTIFIER>` directly under the plan's H1 title.
  - Sub-issue created: add `> Migrated: <IDENTIFIER>` directly under that task's `### Task N:` heading.
  - Spec Document created: add `> Migrated: <Document URL>` directly under the spec's H1 title.
- Dedup at inventory: search the team's issues for the provenance path and for matching titles; hits are proposed as "annotate source, link, do not create".
