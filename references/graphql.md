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

Projects (filter client-side by name from config):

```graphql
query { projects(first: 100) { nodes { id name } } }
```

Workflow states for a team (find Todo / In Progress / Done / Needs Human IDs; `type` is one of backlog, unstarted, started, completed, canceled):

```graphql
query { team(id: "TEAM_ID") { states { nodes { id name type } } } }
```

Labels for a team:

```graphql
query { team(id: "TEAM_ID") { labels { nodes { id name } } } }
```

Issue by identifier (status, description, branch name; re-read before acting):

```graphql
query { issue(id: "DEV-123") { id identifier title description branchName state { name } } }
```

Sub-issues and relations of a parent:

```graphql
query { issue(id: "DEV-100") { children { nodes { id identifier title state { name } } } relations { nodes { type relatedIssue { identifier } } } } }
```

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

Update an issue (status, description with ticked checkboxes, labels):

```graphql
mutation {
  issueUpdate(id: "ISSUE_ID", input: {
    stateId: "STATE_ID",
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

## Notes

- Escape the JSON when embedding GraphQL in `-d`; prefer a heredoc into a variable, or `--data @file`.
- Rate limits are generous for this workflow's volume; on a 429, wait and retry once, then fall back per the access ladder.
- The `branchName` field on an issue is the Linear-formatted branch name; use it verbatim for the feature branch.
