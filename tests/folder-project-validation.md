# Folder project validation record

Started 2026-12-01 on branch `brad/home-repo-target-resolution`, for the design in `docs/specs/2026-11-28-target-repo-and-folder-projects-design.md` and the plan in `docs/plans/2026-11-30-target-repo-and-folder-projects.md`. This file holds Task 1's answers for the folder-project half; the plan's last task adds the commands run and the scenario results.

Nothing in this section touched a live Linear workspace: no Linear token was available to the session. Schema evidence comes from unauthenticated introspection of `https://api.linear.app/graphql` on 2026-12-01 (type and field names, argument types, and the schema's own descriptions). Documentation was read on the same date. Each answer says what is still unverified and the exact check to run.

## Open before building

### 1. One issue filter with a team id, an open state type, and a case-insensitive description match

**Answer: valid by schema, so the fallback is not applied.** `LinearClient.spec_parents` stays in the plan's tasks 4 and 5, and the audit gains no fallback row in task 15.

Evidence, from introspection:

```text
Query.issues(filter: IssueFilter, after: String, first: Int, ...): IssueConnection!
IssueFilter.team: TeamFilter                     TeamFilter.id: IDComparator (eq, neq, in, nin)
IssueFilter.state: WorkflowStateFilter           WorkflowStateFilter.type: StringComparator (nin: [String!])
IssueFilter.description: NullableStringComparator (containsIgnoreCase: String)
```

Linear's filtering guide (`https://linear.app/developers/filtering`) says every field named in a filter must match, the conditions being merged with a logical and, and lists `containsIgnoreCase` as the case-insensitive `contains`. The script already sends a team condition and a state condition in one filter (`issues_in_states`), which the live run of 2026-11-17 exercised.

Cost, from `https://linear.app/developers/rate-limiting`: a property costs 0.1 point and an object 1 point, a connection multiplies its children by the page size (50 when none is given), one query may not exceed 10,000 points, and an OAuth app has 5,000 requests and 2,000,000 complexity points an hour. `spec_parents` selects the same fields with the same page size as the existing listings, so a page costs what a page of `issues_in_states` costs, and the number of pages follows the number of matches (this repository's open to-spec parents on the team), not the size of the team.

Unverified:

- The query against a live workspace, including that a needle with `://` and slashes matches as written.
- How long the server takes to scan descriptions on a large team. Check: with the Action's token, run the `spec_parents` query on a team with several thousand open issues; record the duration, the page count, and the `X-Complexity` and `X-RateLimit-Complexity-Remaining` response headers.

### 2. How `project(id:)` answers for a deleted project and for another workspace's id

**Answer: never null. An id Linear cannot resolve is a GraphQL error, and a deleted project is probably still returned for 30 days, marked as trashed.**

Evidence:

- `Query.project(id: String!): Project!` is non-null, so a missing project cannot come back as `project: null`; the request fails with an error. The script classifies an error whose message contains `Entity not found`, or whose code is `ENTITY_NOT_FOUND`, as not found (`LinearClient._rejection`), and the live run of 2026-11-17 saw `Entity not found: Team` from `team(id:)` for a team the token could not read.
- The schema describes `Query.project` as also returning archived projects, and `Project.trashed` as true for a project in the trash, which is also archived and can be restored. Linear's guide (`https://linear.app/docs/projects`, "Delete a project") keeps a deleted project under "Recently deleted projects" for 30 days before removing it permanently.

Consequence for the plan, applied in this commit: task 4's `project_issues` selects `trashed` and raises `ProjectNotFound` when it is true, as well as for a not-found error and for a null project. That covers a deleted project whichever way Linear answers during the 30 days. An archived project that is not trashed is still listed; whether it is archived is the audit's question (decision 29's row `Folder projects / team`).

Unverified, each needing a scratch workspace and the Action's token:

- The exact error for a random UUID, and for a project id from a second workspace (expected: `Entity not found: Project`).
- Whether a project in the trash is returned by `project(id:)`, with which values of `trashed` and `archivedAt`, and what `issues(first: 1)` returns under it. Check: create a scratch project, delete it, and query it.
- The answer after permanent deletion (expected: the not-found error). This takes 30 days or a workspace that already has such an id.

### 3. Several project ids in one filter, or one query per project

**Answer: both are valid; the Action uses one query per project, and session recipes may use one filter.**

Evidence, from introspection:

```text
IssueFilter.project: NullableProjectFilter
NullableProjectFilter.id: EntityIdentifierIDComparator (eq, neq, in: [ID!], nin)
```

The comparator's description says an identifier that does not resolve matches nothing in `eq` or `in`. So `issues(filter: { project: { id: { in: [...] } } })` silently returns nothing for a project Linear does not return, and cannot tell a missing project from an empty one.

Consequence:

- The Action must report `folder project not found: <path>`, so it lists each project through `project(id:)`, one query per project, as the plan's task 5 already has it.
- The recipes in `references/graphql.md` that only build a view (orientation's project-scoped queries, the live-map lookup) may send one `issues` query with `project: { id: { in: [...] } }`. A project missing from that view is reported by the Action and the audit, not by the view. Task 11 writes them that way.

Unverified: the `in` form against a live workspace. Check: run one of the Spine recipes with two project ids, one of them a random UUID, and confirm the issues of the real project come back and no error is raised.

### 4. What the Linear MCP's issue calls return

**Answer: the description and the team id come back from both calls; attachments only from `get_issue`; the parent's description from neither.**

Evidence: the tool definitions of Linear's hosted MCP server as connected to this session, read on 2026-12-01. No call was made, so no workspace data was read; the definitions give the fields a caller may select.

| Wanted | `list_issues` | `get_issue` |
|---|---|---|
| Description | `description` | `description` |
| Team id | `teamId` (and `team`) | `teamId` (and `team`) |
| Project id | `projectId` (and `project`) | `projectId` (and `project`) |
| Parent | `parentId` only | `parentId` only |
| Parent's description | no | no; a second `get_issue` on `parentId` |
| Attachments | no | `attachments` |

`list_issues` filters by one `team` (name or id), one `project`, a `state` (type, name, or id), and a `query` that searches titles and descriptions. It has no team-id-plus-`containsIgnoreCase` filter and takes one project at a time.

Consequence:

- **The spec-parent lookup through MCP** is `list_issues` with the team and `query` set to the spec path, after which the session keeps the issues whose `Spec:` permalink names this repository. The GraphQL recipe is the precise form.
- **Orientation's tie test** (description, parent's description, attachments on In Progress issues) costs one `list_issues`, then one `get_issue` per In Progress issue for attachments and one per distinct parent. The GraphQL recipe reads all three in one query, so `references/graphql.md` stays the preferred route and MCP the fallback, as the access ladder already orders them.
- **The id rule** (decision 10) is checkable through MCP: `teamId` is selectable on both calls.

Unverified:

- The shape of the returned `team`, `project`, and `attachments` values, and how `query` matches (substring or full text, and whether case matters). Check: in a scratch workspace, call `get_issue` with `fields: ["teamId", "parentId", "description", "attachments"]` on an issue with a PR attachment, and `list_issues` with a `query` of a spec path in another case.
- Another MCP server, or an older version of this one, may select different fields. The contract already says to fall back to GraphQL when a call lacks what a rule needs.

## GraphQL recipes (plan task 11)

Checked 2026-12-01 without a Linear token and without a new introspection call. Each changed document in `references/graphql.md` was checked against the schema facts recorded above and against fields an existing recipe or the status Action's client already selects. None has been run against a live workspace.

| Recipe | Filter and fields | Evidence |
|---|---|---|
| Spec-parent lookup (Lifecycle reads) | `team: { id: { eq } }`, `description: { containsIgnoreCase }`, `project { id }` | Item 1's introspection; `project { id }` is selected by the Spine recipes |
| Live maps (Wayfinding) | `team: { id: { eq } }`, `project: { id: { in } }` | Items 1 and 3 |
| Open parents, In Progress and Needs Human, release scope (Spine) | `team: { id: { eq } }`, `project: { id: { in } }`, `project { id }` | Items 1 and 3 |
| In Progress and Needs Human (Spine) | `description`, `parent { identifier description }`, `attachments(first: 20) { nodes { url } pageInfo { hasNextPage endCursor } }` | `parent` and `description` are selected by the Lifecycle context query; the attachments connection and `url` are the client's `attachments` query |
| Extra projects, issues by number (Spine) | `team: { id: { eq } }` | Item 1 |
| Back-link mutation (Spine) | the literal `Project spine (OWNER/NAME): LINK` in `description` | text only; `projectUpdate` is unchanged |
| Issues of a project, permalink listing (Status Action) | copied from `LinearClient.project_issues` and `LinearClient.spec_parents` | the text each recipe shows was compared with the query the client sends, captured by replacing `_pages` in a scratch script |

Unverified, each needing a live workspace:

- Every recipe in the table, run once with `LINEAR_API_KEY`. Check: run each with the scratch team's id and two project ids, one of them a random UUID, and confirm the real project's issues come back with no error (item 3's check covers the `in` form).
- The complexity of the In Progress recipe, which selects `children` at the default page size and `attachments(first: 20)` for 100 issues. Check: run it on the scratch team and record the `X-Complexity` response header; if it exceeds Linear's limit of 10,000 points, lower `first` and page.
- The back-link line as Linear stores it. Check: append it to a scratch project's description with the mutation and read the description back.
