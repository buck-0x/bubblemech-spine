# Linear GraphQL Recipes

Fallback when no Linear MCP tools are available. Requires `LINEAR_API_KEY` in the environment (a personal API key; passed directly, no `Bearer` prefix).

Base invocation (all examples below substitute the `query` value):

```bash
curl -s https://api.linear.app/graphql \
  -H "Content-Type: application/json" \
  -H "Authorization: $LINEAR_API_KEY" \
  -d '{"query": "query { viewer { id name } }"}'
```

Always capture the returned `id` fields; every mutation below takes IDs, not names or keys.

## Lookups

Who am I (for self-assignment):

```graphql
query { viewer { id name } }
```

Teams and their IDs:

```graphql
query { teams { nodes { id key name } } }
```

Projects on the team (find the repo's project by name; a non-null `archivedAt` means archived, and archived projects are returned only with `includeArchived: true`; find-or-reuse callers reuse only a project whose `archivedAt` is null):

```graphql
query { team(id: "TEAM_ID") { projects(first: 100, includeArchived: true) { nodes { id name url archivedAt } } } }
```

Projects named after the repo, across the workspace (setup and migration find the project before the team; the name test is a case-insensitive substring, so confirm the match; reuse only a node whose `archivedAt` is null; `teams` shows where each lives):

```graphql
query { projects(first: 50, includeArchived: true, filter: { name: { containsIgnoreCase: "repo-name" } }) { nodes { id name url archivedAt teams { nodes { id key name } } } } }
```

A project's teams (the repo's team is derived from its project; a project may sit on several teams):

```graphql
query { project(id: "PROJECT_ID") { id name archivedAt teams { nodes { id key name } } } }
```

Workflow states for a team (find Todo / In Progress / Done / Needs Human IDs; `type` is one of backlog, unstarted, started, completed, canceled):

```graphql
query { team(id: "TEAM_ID") { states { nodes { id name type } } } }
```

Labels for a team:

```graphql
query { team(id: "TEAM_ID") { labels { nodes { id name } } } }
```

Issue by identifier (status, description, branch name, creation time for the retirement baseline; re-read before acting):

```graphql
query { issue(id: "DEV-123") { id identifier title description branchName createdAt state { name type } labels { nodes { id name } } project { id archivedAt } } }
```

Sub-issues and relations of a parent:

```graphql
query { issue(id: "DEV-100") { children { nodes { id identifier title state { name } project { id archivedAt } } } relations { nodes { type relatedIssue { identifier } } } } }
```

## Lifecycle reads

For `linear-tracking`, read context, incoming blockers, and comments separately so each connection can be paginated independently. Field shapes follow the [Linear schema](https://raw.githubusercontent.com/linear/linear/master/packages/sdk/src/schema.graphql); cursor handling follows [Linear pagination](https://linear.app/developers/pagination).

Context and ownership (compare the team ID against the contract before writes; note the project, which may be any project of the team, or none):

```graphql
query {
  issue(id: "DEV-123") {
    id identifier url title description branchName
    team { id key } project { id name archivedAt }
    state { id name type } assignee { id name }
    labels { nodes { id name } }
    parent { id identifier }
    children { nodes { identifier state { type } } }
    relations(first: 50) { nodes { type relatedIssue { identifier state { type } } } }
  }
}
```

`children` and the outgoing `relations` (type `blocks`, where `relatedIssue` is the blocked issue) let the finish boundary find the release-scope issue this implementation issue feeds and check whether every dependency is closed. The `labels` connection is how the lifecycle reads completion scope: the contract's scope label (default `scope:release`) present means release scope; absent, or release tracking off, means implementation scope.

Spec-parent lookup (project issues whose description mentions a spec path; keep only to-spec parents as the tracker contract defines them):

```graphql
query { issues(filter: { project: { id: { eq: "PROJECT_ID" } }, description: { contains: "docs/specs/2026-10-14-retry-policy.md" } }) { nodes { id identifier title description labels { nodes { name } } state { name type } } } }
```

Incoming dependencies; only `type: blocks` entries are blockers, and `issue` is the blocker:

```graphql
query($after: String) {
  issue(id: "DEV-123") {
    inverseRelations(first: 100, after: $after) {
      nodes { type issue { id identifier state { name type } } }
      pageInfo { hasNextPage endCursor }
    }
  }
}
```

Comments for question/completion deduplication and unknown-outcome recovery:

```graphql
query($after: String) {
  issue(id: "DEV-123") {
    comments(first: 100, after: $after) {
      nodes { id body user { id } }
      pageInfo { hasNextPage endCursor }
    }
  }
}
```

Start each connection with variables `{"after": null}`; while its `hasNextPage` is true, repeat with its `endCursor`. Exhaust the connection before concluding there is no blocker or matching comment. Read failures or partial responses leave that conclusion unknown. After an uncertain mutation, reconcile these reads before retrying; inspect GraphQL `errors` and mutation `success` as well as HTTP status.

## Mutations

Create an issue: include `projectId`, `labelIds`, `assigneeId`. For a sub-issue add `parentId`.

```graphql
mutation {
  issueCreate(input: {
    teamId: "TEAM_ID",
    projectId: "PROJECT_ID",
    title: "Ticket title",
    description: "## What to build\n...",
    parentId: "PARENT_ISSUE_ID",
    labelIds: ["LABEL_ID"],
    assigneeId: "VIEWER_ID"
  }) { success issue { id identifier url branchName } }
}
```

Update an issue (status, description with ticked checkboxes, labels, project; the migration backfill sets `projectId` on issues that have none):

```graphql
mutation {
  issueUpdate(id: "ISSUE_ID", input: {
    stateId: "STATE_ID",
    projectId: "PROJECT_ID",
    description: "- [x] Criterion 1..."
  }) { success }
}
```

Comment on an issue:

```graphql
mutation {
  commentCreate(input: { issueId: "ISSUE_ID", body: "Completed: ... Verification: ... Commits: abc1234" }) { success }
}
```

Correct your existing completion summary, after reading its body and confirming authorship; send the complete revised body:

```graphql
mutation {
  commentUpdate(id: "COMMENT_ID", input: { body: "Completed: ... Verification: ... Commits: abc1234" }) { success }
}
```

Relation between issues (`type`: blocks or related; the issue in `issueId` blocks `relatedIssueId`):

```graphql
mutation {
  issueRelationCreate(input: { issueId: "BLOCKER_ID", relatedIssueId: "BLOCKED_ID", type: blocks }) { success }
}
```

Create a document in a project (long-form spec):

```graphql
mutation {
  documentCreate(input: { title: "Spec: Feature Name", content: "...", projectId: "PROJECT_ID" }) { success document { id url } }
}
```

Create a label (setup, or on demand):

```graphql
mutation {
  issueLabelCreate(input: { teamId: "TEAM_ID", name: "ready-for-agent" }) { success issueLabel { id } }
}
```

Create the Needs Human state (setup):

```graphql
mutation {
  workflowStateCreate(input: { teamId: "TEAM_ID", name: "Needs Human", type: "started", color: "#F2994A" }) { success workflowState { id } }
}
```

Create the repo's project (setup, or migration when the adapter has none). Search first (Lookups, "Projects named after the repo") and reuse a live one; create only when nothing matches, on the confirmed team:

```graphql
mutation {
  projectCreate(input: { teamIds: ["TEAM_ID"], name: "repo-name" }) { success project { id name url } }
}
```

## Wayfinding

Only relevant when the tracker file carries a "Wayfinding operations" section.

Find the live map(s) in the configured project:

```graphql
query {
  issues(filter: {
    team: { key: { eq: "TEAM_KEY" } },
    project: { id: { eq: "PROJECT_ID" } },
    labels: { name: { eq: "wayfinder:map" } },
    state: { type: { nin: ["completed", "canceled"] } }
  }) { nodes { id identifier title url project { id archivedAt } } }
}
```

The retrofit lane's candidate sweep (`references/migrate-retrofit.md`, Inventory step 2) drops the `project` line from this filter, because a legacy repo's map is not yet in any project; it then keeps only the maps that reference names as this repo's, since a team can hold other repositories' maps. This recipe, the sub-issues recipe, and the issue-by-identifier recipe (Lookups) all return `project { id archivedAt }` for that sweep: a null `project` means the candidate has none, and a non-null `archivedAt` means it sits in an archived project.

Frontier candidates (open, unassigned children of the map, with their blockers):

```graphql
query {
  issue(id: "MAP_ID") {
    children(first: 100, filter: {
      assignee: { null: true },
      state: { type: { nin: ["completed", "canceled"] } }
    }) {
      nodes {
        id identifier title url
        inverseRelations { nodes { type issue { identifier state { type } } } }
      }
    }
  }
}
```

Filter client-side: a candidate is on the frontier when every `inverseRelations` node of `type` `blocks` has a blocker whose `state.type` is `completed` or `canceled`. (Relations on the blocker side appear under `relations`; relations pointing at an issue, i.e. its blockers, appear under `inverseRelations`.)

Claim and release are `issueUpdate` with `assigneeId: "VIEWER_ID"` and `assigneeId: null` respectively.

## Spine

Recipes `orient-spine` and `setup-spine` need. Filter client-side where noted.

Open parent issues in the configured project (issues with at least one sub-issue, not completed or canceled), filtered server-side:

```graphql
query { issues(first: 100, filter: { team: { key: { eq: "TEAM_KEY" } }, project: { id: { eq: "PROJECT_ID" } }, state: { type: { nin: ["completed", "canceled"] } }, children: { length: { gt: 0 } } }) { nodes { identifier title description state { name type } project { id } children { nodes { identifier state { type } } } } } }
```

Count open sub-issues client-side: children whose `state.type` is not `completed` or `canceled`.

Open issues in a declared extra project (the contract's `Also works issues from` line) that are assigned to the viewer or whose number appears in this repo's branch names; run once per extra project, drop the `number` clause when no branch carries an identifier, and label each number match by whether its branch is active or stale:

```graphql
query { issues(first: 100, filter: { team: { key: { eq: "TEAM_KEY" } }, project: { id: { eq: "EXTRA_PROJECT_ID" } }, state: { type: { nin: ["completed", "canceled"] } }, or: [{ assignee: { isMe: { eq: true } } }, { number: { in: [60, 61] } }] }) { nodes { identifier title branchName state { name type } assignee { name isMe } } } }
```

Issues in a named state (run once for `In Progress`, once for the state the contract maps to Needs Human; default `Needs Human`):

```graphql
query { issues(first: 100, filter: { team: { key: { eq: "TEAM_KEY" } }, project: { id: { eq: "PROJECT_ID" } }, state: { name: { eq: "In Progress" } } }) { nodes { identifier title branchName assignee { name } state { name } children { nodes { identifier } } } } }
```

Release-scope issues in the configured project, for the Release obligations table (run only when the contract's release tracking is `on`; substitute the configured scope label; keep open ones, and completed or canceled ones whose `completedAt` or `canceledAt` is within the staleness window for the closed-without-evidence check; read the `## Release evidence` block from `description` client-side):

```graphql
query { issues(first: 100, filter: { team: { key: { eq: "TEAM_KEY" } }, project: { id: { eq: "PROJECT_ID" } }, labels: { name: { eq: "scope:release" } } }) { nodes { identifier title description completedAt canceledAt assignee { name } state { name type } children { nodes { identifier state { type } } } inverseRelations(first: 50) { nodes { type issue { identifier state { type } } } } } } }
```

Issues by number, for the `branch without claim` check (one call for every identifier found in branch names; the numbers are the part after `TEAM_KEY-`):

```graphql
query { issues(first: 100, filter: { team: { key: { eq: "TEAM_KEY" } }, number: { in: [142, 150] } }) { nodes { identifier title state { name type } project { id } } } }
```

Project URL, description, and latest update (connections come back newest first, so the single node is the latest; if a live run ever shows the oldest instead, use `last: 1`):

```graphql
query { project(id: "PROJECT_ID") { url description projectUpdates(first: 1, orderBy: createdAt) { nodes { health body createdAt } } } }
```

Append a line to the project description (read `description` first; send the whole new text; `LINK` is the default-branch link to `docs/agents/spine.md`):

```graphql
mutation { projectUpdate(id: "PROJECT_ID", input: { description: "EXISTING TEXT\n\nProject spine: LINK" }) { success } }
```

## Notes

- Escape the JSON when embedding GraphQL in `-d`; prefer a heredoc into a variable, or `--data @file`.
- Rate limits are generous for this workflow's volume; on a 429, wait and retry once, then fall back per the access ladder.
- The `branchName` field on an issue is the Linear-formatted branch name; use it verbatim for the feature branch.
- Older list recipes use `first: 100` without explicit paging; Lifecycle reads includes paging. When a team may exceed that, add `pageInfo { hasNextPage endCursor }` to the selection and repeat with `after: "<endCursor>"` until `hasNextPage` is false.
