# Migration Lane: mattpocock Local Tickets

Read when `/migrate-linear-tracking` detects local ticket files under `.scratch/*/issues/`. These are the files mattpocock-skills' `to-tickets` writes when the tracker is "local files".

## Ticket file format

Path: `.scratch/<feature-slug>/issues/<NN>-<slug>.md`, numbered from `01` in dependency order (blockers first). Body, excerpting the to-tickets template as of mattpocock-skills 1.3.0 (prose lines abbreviated):

```markdown
# <NN>: <Ticket title>

**What to build:** the end-to-end behaviour this ticket makes work.

**Blocked by:** the numbers/titles of the tickets that gate this one, or "None (can start immediately)".

**Status:** ready-for-agent

- [ ] Acceptance criterion 1
- [ ] Acceptance criterion 2
```

Files written by releases before 1.3.0 differ in punctuation only: the H1 separates number and title with an em dash (U+2014) instead of the colon, and the no-blocker value puts an em dash before `can start immediately` instead of the parentheses. Repos commonly hold both forms; parse each.

A `.scratch/<effort>/` directory that holds a `map.md` is a local `/wayfinder` map, not a to-tickets feature set: its files under `issues/` carry `Type:` lines and `Status: claimed` or `Status: resolved`, not triage roles. This lane does not import it. List it in the manifest as `local wayfinder map, not imported` so your human partner can chart it again in Linear under the adapter's Wayfinding operations.

## Parsing rules

- **Title:** the text after the H1's ticket number and its separator (a colon, or an em dash in pre-1.3.0 files); truncate to 255 characters for the Linear title.
- **Edges:** each entry in "Blocked by" names a blocker; create the native relation with the blocker issue blocking this ticket's issue (mind the direction). Normalize each value first: trim whitespace, strip surrounding quotes and one trailing period, and compare case-insensitively. Only three normalized values mean no relations: `none`, `none (can start immediately)`, and the pre-1.3.0 `none`, em dash (U+2014), `can start immediately`, space-separated. Any other value names blockers, even a title that begins with `None`. Each blocker must match a ticket in the same feature set by number or title; an unmatched reference (for example a no-blocker phrase written with a hyphen or en dash) is a manifest error your human partner resolves at the confirm gate, never dropped or guessed. Absence of a relation means parallelizable.
- **Cycle check:** build the edge graph across the feature set and reject cycles at inventory time; a cycle is a manifest error the human resolves at the confirm gate, not something to repair silently.
- **Status:** the `**Status:**` value is a triage role; map it to the Linear label of the same name, or to its recorded override.
- **Completion:** a ticket counts as completed when every acceptance checkbox is ticked. Import scope (open only; open plus completed; everything) is chosen per feature-slug set at the confirm gate; opted-in completed tickets are created directly in Done.

## Mapping

| Ticket element | Linear entity |
|---|---|
| Ticket file | Issue, created in dependency order (blockers first) in the project the routing rule gives (`references/folder-projects.md`, "Where a new item is created"), passed as `projectId` and named in the manifest per item; sub-issue when a parent issue is named in the ticket files or by your human partner at the confirm gate, standalone otherwise |
| Blocked-by entry | Native `blocks` relation, blocker blocks blocked |
| Acceptance criteria | Markdown checklist in the issue description |
| Status triage role | Linear label (plus the `agent` label on every created issue; self-assign, and treat assignment failure as non-fatal) |

## Destination project

A destination is always one of this repository's projects: the home project plus every folder project (`references/folder-projects.md`). Inventory proposes one destination per ticket file and lists it in the manifest; nothing is created until the gate approves it.

- **A fallback file's `Project:` line.** A file the lifecycle's local fallback wrote records its intended project as a `Project: <name> (id <id>)` line. When that id is still one of this repository's projects, the file is created there. When it is not (the folder file was deleted, the project was archived, or the id belongs to another repository's project), ask at the confirm gate which of this repository's projects applies; never fall back to the home project silently.
- **A sub-issue follows its parent** when the parent sits in one of this repository's projects, or is this repository's to-spec parent wherever it sits. Under any other parent it goes to the home project. A ticket whose destination departs from its parent's, because your human partner named another of this repository's projects for it, is named as such in the manifest.
- **A standalone ticket with no `Project:` line** goes by the routing rule for new top-level work: the project your human partner names; otherwise the paths the ticket says it will change (all under folders of one project: that project; all outside every folder: the home project); otherwise, mixed or none, one question at the confirm gate. A repository with no folder file proposes the home project for every such ticket, with no question.

## Provenance and annotation

- `.scratch/` is typically gitignored, so the provenance line uses the untracked form: `Migrated from <repo-relative path> (untracked, YYYY-MM-DD)`. Use the tracked form `Migrated from <repo-relative path> @ <short-sha>` only when the file is actually committed.
- Annotate each ticket file directly under its H1 with `> Migrated: <IDENTIFIER>`, immediately after its issue is created, never batched. A crash mid-run then leaves at most one unannotated issue, which the inventory's Linear-side provenance search still catches.
- Dedup at inventory: search the team's issues for the provenance path and for matching titles; hits are proposed as "annotate source, link, do not create".
