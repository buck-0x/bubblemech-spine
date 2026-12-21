# Linear GraphQL Recipes

**Which copy to read.** The plugin ships this file as `graphql.md` in its `references` folder, and setup copies it unchanged into a repository as `docs/agents/linear-graphql.md`, a generated file. A session with the plugin reads the plugin's copy, in every repository it works on, a target repository included, even where a tracker contract names the installed copy; the installed copy is for a session without the plugin, and may be an earlier revision. Repository rules go in the tracker contract, never in the installed copy: migration replaces one nobody edited without asking, and asks before it replaces an edited one. Access restrictions stay each repository's own: read them from the contract of the repository the work is in.

Fallback when no Linear MCP tools are available. Requires a Linear personal API key in the environment (passed directly, no `Bearer` prefix), in the variable the tracker contract names on its `API key variable` line under "Where issues live", `LINEAR_API_KEY` when it names none. A personal key belongs to one workspace, so each repository's contract can name the variable that holds its workspace's key.

Base invocation (all examples below substitute the `query` value). It reads the variable's name from the contract and accepts only a plain environment variable name (`^[A-Za-z_][A-Za-z0-9_]*$`). The name comes from a file in the repository, so nothing read from that line is ever typed into a command by hand: a line that fails the check stops the call, and the fix is to correct the line. The key's value is never printed, logged, or echoed.

```bash
contract=docs/agents/issue-tracker.md  # the target repository's contract
key_var=LINEAR_API_KEY                 # used when the contract has no line
key_line=$(grep -m 1 '^- API key variable:' "$contract" 2>/dev/null)
if [ -n "$key_line" ]; then
  key_var=$(printf '%s\n' "$key_line" | sed 's/^- API key variable:[[:space:]]*//; s/[[:space:]]*$//; s/^`\(.*\)`$/\1/')
fi
if ! printf '%s\n' "$key_var" | grep -Eqx '[A-Za-z_][A-Za-z0-9_]*'; then
  echo "The API key variable line in $contract is not a plain environment variable name; correct the line." >&2; false
elif [ -z "$(printenv "$key_var")" ]; then
  echo "$key_var is not set in the environment; $contract names it as the Linear API key variable." >&2; false
else
  curl -s https://api.linear.app/graphql \
    -H "Content-Type: application/json" \
    -H "Authorization: $(printenv "$key_var")" \
    -d '{"query": "query { viewer { id name } }"}'
fi
```

Run it from the target repository's root, or set `contract` to the contract's absolute path. Before a contract exists (setup, or migration with no adapter), `key_var=` holds the name your human partner gave instead of `LINEAR_API_KEY`; the same check applies to it. Once the block has passed its check in a session, later calls may write the checked name directly, as `-H "Authorization: $LINEAR_API_KEY"` with that name in place. An unset variable is the ladder's next rung, reported under the variable's own name.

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

`children` and the outgoing `relations` (type `blocks`, where `relatedIssue` is the blocked issue) let the finish boundary find the release-scope issue this implementation issue feeds and check whether every dependency is merged or canceled. The `labels` connection is how the lifecycle reads completion scope: the contract's scope label (default `scope:release`) present means release scope; absent, or release tracking off, means implementation scope.

Spec-parent lookup (issues on the team whose description mentions a spec path, matched without regard to case, in whatever project they sit; a to-spec parent is found by its permalink, never by its project, so the filter names the team and no project. Keep only to-spec parents as the tracker contract defines them, whose `Spec:` permalink names this repository; the same path in another repository's spec is dropped by that test. `project` says where a parent sits, which is where its children are created). Page to the end before concluding that the spec has no parent, since the search is team-wide and a second parent is published on a miss:

```graphql
query($after: String) { issues(first: 50, after: $after, filter: { team: { id: { eq: "TEAM_ID" } }, description: { containsIgnoreCase: "docs/specs/2026-10-14-retry-policy.md" } }) { nodes { id identifier title description labels { nodes { name } } state { name type } project { id } } pageInfo { hasNextPage endCursor } } }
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

A blocker is not open when it has merged or been canceled. Read merged from the contract's "Promotion path", not from `state.type` alone: the blocker's `state.type` is `completed` (a completed state counts as merged), `canceled`, or the `state.name` is a non-final status on the path (every row's status except the last) or is listed under "Also merged on this team". Any other status, a mapped release stage included, counts as not merged and is reported with the status named; it is never silently treated as open or merged.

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

Create an issue: include `projectId`, `labelIds`, `assigneeId`. For a sub-issue add `parentId`. `projectId` is always passed, never left for Linear to choose: it is the project the contract's routing rule gives (the rules under "Where issues live"), which is one of this repository's projects (the home project or a folder project) or the project of this repository's to-spec parent wherever that parent sits. Under a cross-repository parent, `parentId` may name an issue on another team: a ticket that lands in another repository is created on that repository's team, in the project that repository's rules give, as a sub-issue of the lead's parent, with its `Lands in:` line in the description (the plugin's reference `cross-repo.md`, "Creating a ticket for a member"). Linear accepted a `parentId` on another team, and a `blocks` relation across teams, in every case checked; a refused parent falls to the fallback in that reference, never to a ticket with no parent.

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

Create a document in a project (long-form spec). `projectId` is always passed: the project the contract's routing rule gives, which for a retired spec's Document is the parent issue's project when that is one of this repository's projects or the parent is this repository's to-spec parent, and otherwise the home project:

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

Find the live map(s) in this repository's projects (the home project and every folder project, one `in` filter for all of them; with no folder file the list holds the home project alone). A map found in a project marked `Shared with other repositories: yes` is confirmed with your human partner before it is worked, even when it is the only one:

```graphql
query {
  issues(filter: {
    team: { id: { eq: "TEAM_ID" } },
    project: { id: { in: ["PROJECT_ID", "FOLDER_PROJECT_ID"] } },
    labels: { name: { eq: "wayfinder:map" } },
    state: { type: { nin: ["completed", "canceled"] } }
  }) { nodes { id identifier title url project { id archivedAt } } }
}
```

A project id that Linear does not return matches nothing in `in`, so this view cannot tell a missing project from an empty one; the status Action and `validate-linear-settings` report a missing project, not this view. The retrofit lane's candidate sweep (the plugin's reference `migrate-retrofit.md`, Inventory step 2) drops the `project` line from this filter, because a legacy repo's map is not yet in any project; it then keeps only the maps that reference names as this repo's, since a team can hold other repositories' maps. This recipe, the sub-issues recipe, and the issue-by-identifier recipe (Lookups) all return `project { id archivedAt }` for that sweep: a null `project` means the candidate has none, and a non-null `archivedAt` means it sits in an archived project.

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
        inverseRelations(first: 50) {
          nodes { type issue { identifier state { name type } } }
          pageInfo { hasNextPage endCursor }
        }
      }
    }
  }
}
```

Filter client-side: a candidate is on the frontier when every `inverseRelations` node of `type` `blocks` has a blocker that is merged or canceled. A blocker is merged when its `state.type` is `completed`, when its `state.name` is a non-final status on the contract's "Promotion path" (every row's status except the last), or when its `state.name` is listed under "Also merged on this team"; it is canceled when its `state.type` is `canceled`. A status the contract does not recognize counts as not merged and is reported. When a candidate's `hasNextPage` is true, finish its blockers with a per-issue query, `issue(id: "<candidate>") { inverseRelations(first: 50, after: $after) { nodes { type issue { identifier state { name type } } } pageInfo { hasNextPage endCursor } } }`, before deciding the candidate has no open blocker. (Relations on the blocker side appear under `relations`; relations pointing at an issue, i.e. its blockers, appear under `inverseRelations`.)

Claim and release are `issueUpdate` with `assigneeId: "VIEWER_ID"` and `assigneeId: null` respectively.

## Spine

Recipes `orient-spine` and `setup-spine` need. Filter client-side where noted.

The project-scoped views below run across this repository's projects: the home project and every folder project, in one `in` filter (`["PROJECT_ID", "FOLDER_PROJECT_ID"]`; with no folder file the list holds the home project alone). A project id that Linear does not return matches nothing in `in`, so these views cannot tell a missing project from an empty one; the status Action and `validate-linear-settings` report it. `project { id }` says which of them an issue sits in, for the briefing's `Project` column.

Open parent issues in this repository's projects (issues with at least one sub-issue, not completed or canceled), filtered server-side:

```graphql
query { issues(first: 100, filter: { team: { id: { eq: "TEAM_ID" } }, project: { id: { in: ["PROJECT_ID", "FOLDER_PROJECT_ID"] } }, state: { type: { nin: ["completed", "canceled"] } }, children: { length: { gt: 0 } } }) { nodes { identifier title description state { name type } project { id } children { nodes { identifier description state { name type } labels { nodes { name } } } } } } }
```

Count open sub-issues client-side: children whose `state.type` is not `completed` or `canceled`. The same read gives each sub-issue's state name and labels, and its description reduced to its `Lands in:` line, which tell whether the parent is cross-repository, which sub-issues land in this repository, and which implementation-scope sub-issue sits at a status the contract does not recognize (the scope label leaves a sub-issue out). Keep only that line of each child's description as it arrives. The same read serves a parent reached from a member: query it by identifier with the same `children` selection (the plugin's reference `cross-repo.md`).

Open issues in a declared extra project (the contract's `Also works issues from` line) that are assigned to the viewer or whose number appears in this repo's branch names; run once per extra project, drop the `number` clause when no branch carries an identifier, and label each number match by whether its branch is active or stale:

```graphql
query { issues(first: 100, filter: { team: { id: { eq: "TEAM_ID" } }, project: { id: { eq: "EXTRA_PROJECT_ID" } }, state: { type: { nin: ["completed", "canceled"] } }, or: [{ assignee: { isMe: { eq: true } } }, { number: { in: [60, 61] } }] }) { nodes { identifier title branchName state { name type } assignee { name isMe } } } }
```

Issues in a named state in this repository's projects (run once for `In Progress`, once for the state the contract maps to Needs Human; default `Needs Human`). In a project marked `Shared with other repositories: yes`, orientation's tie test reads three things from this one query: the issue's `description` and its parent's `description` (a `Spec:` permalink naming this repository), and its attachments' `url`s (a PR under `https://github.com/<owner>/<name>/pull/`, or this repository's path record ending in `/actions/workflows/status-action.yml`). When an issue's `attachments` reports another page, finish it with the issue-attachments query under "PR attachments" before deciding the issue is not tied:

```graphql
query { issues(first: 100, filter: { team: { id: { eq: "TEAM_ID" } }, project: { id: { in: ["PROJECT_ID", "FOLDER_PROJECT_ID"] } }, state: { name: { eq: "In Progress" } } }) { nodes { identifier title description branchName assignee { name } state { name } project { id } parent { identifier description } attachments(first: 20) { nodes { url } pageInfo { hasNextPage endCursor } } children { nodes { identifier } } } } }
```

Release-scope issues in this repository's projects, for the Release obligations table (run only when the contract's release tracking is `on`; substitute the configured scope label; keep open ones, and completed or canceled ones whose `completedAt` or `canceledAt` is within the staleness window for the closed-without-evidence check; read the `## Release evidence` block from `description` client-side):

```graphql
query { issues(first: 100, filter: { team: { id: { eq: "TEAM_ID" } }, project: { id: { in: ["PROJECT_ID", "FOLDER_PROJECT_ID"] } }, labels: { name: { eq: "scope:release" } } }) { nodes { identifier title description completedAt canceledAt assignee { name } state { name type } project { id } children { nodes { identifier state { type } } } inverseRelations(first: 50) { nodes { type issue { identifier state { type } } } } } } }
```

Issues by number, for the `branch without claim` check (one call for every identifier found in branch names; the numbers are the part after `TEAM_KEY-`, which is text matching, and they are resolved on the team id; `project { id }` is compared with this repository's projects):

```graphql
query { issues(first: 100, filter: { team: { id: { eq: "TEAM_ID" } }, number: { in: [142, 150] } }) { nodes { identifier title state { name type } project { id } } } }
```

### Relations and ties

Open issues of this repository's projects with what the briefing's `## Led elsewhere`, `## Waiting on`, and `## Others wait on` sections and the tie test of the plugin's reference `folder-projects.md` ("Shared projects") need, in one request: each issue's own description, its parent's identifier and description, its attachments' URLs, and both relation directions with each related issue's identifier, state name and type, team key, project name, and description. Relation pages are 20. When an issue's `attachments` reports another page, finish it with the issue-attachments query under "PR attachments"; when `relations` or `inverseRelations` does, finish it with a per-issue query for that field at `first: 50`. Repeat the outer query with `after: "<endCursor>"` while `hasNextPage` is true.

```graphql
query { issues(first: 100, filter: { team: { id: { eq: "TEAM_ID" } }, project: { id: { in: ["PROJECT_ID", "FOLDER_PROJECT_ID"] } }, state: { type: { nin: ["completed", "canceled"] } } }) { nodes { identifier title description state { name type } project { id name } parent { identifier description } attachments(first: 20) { nodes { url } pageInfo { hasNextPage endCursor } } relations(first: 20) { nodes { type relatedIssue { identifier description state { name type } team { key } project { name } } } pageInfo { hasNextPage endCursor } } inverseRelations(first: 20) { nodes { type issue { identifier description state { name type } team { key } project { name } } } pageInfo { hasNextPage endCursor } } } pageInfo { hasNextPage endCursor } } }
```

In `relations` the issue is the source and `relatedIssue` the other end; in `inverseRelations` the other end is `issue`. A `blocks` entry in `inverseRelations` is a blocker of this issue; one in `relations` is an issue this one blocks. Most of the reply is description text, so reduce each description client-side as it arrives: keep only the `Lands in:` and `Spec:` lines of the issue's, its parent's, and each related issue's description, and drop the rest. Two `Lands in:` lines, or one that does not parse, read as no line (the plugin's reference `cross-repo.md`). A blocker's state is read as merged, open, canceled, or not recognized by the contract's merged reading (the plugin's reference `cross-repo.md`, "Order across repositories").

Where GraphQL is unavailable, use the MCP: one single-issue read per open issue of this repository, asking for its relations (the listing call returns none), and one more per related issue, since a relation entry carries an identifier and a title and no state, team, project, or description.

Project URL, description, and latest update, read for the home project (the briefing's latest project update stays the home project's, and the spine back-link goes on the home project only; connections come back newest first, so the single node is the latest; if a live run ever shows the oldest instead, use `last: 1`):

```graphql
query { project(id: "PROJECT_ID") { url description projectUpdates(first: 1, orderBy: createdAt) { nodes { health body createdAt } } } }
```

Append a line to the project description (read `description` first; send the whole new text; `LINK` is the entry-branch link to `docs/agents/spine.md`, and `OWNER/NAME` is this repository's GitHub owner and name, so two repositories' lines can sit in one description). An old `Project spine: <link>` line whose link is this repository's counts as present: send nothing. An old line whose link is another repository's is left as it is, and the new line is appended:

```graphql
mutation { projectUpdate(id: "PROJECT_ID", input: { description: "EXISTING TEXT\n\nProject spine (OWNER/NAME): LINK" }) { success } }
```

## Status Action

Recipes for the reads and writes the plugin's template `status_action.py` makes (installed as `.github/scripts/status_action.py`; its Linear section is the source). Each query below is copied from the client, with the same fields, filters, and page sizes, so the reference and the script agree. The Action authenticates with a client-credentials token (see "Client-credentials token"), not a personal API key: send `Authorization: Bearer <token>`.

Every connection pages. Start with variables `{"after": null}` and repeat with the previous page's `endCursor` while `hasNextPage` is true; a page that reports another page without a cursor is a failure, not the end.

### Issue reads

Team states (the path, role, and stage statuses are matched to these by name):

```graphql
query($id: String!, $after: String) { team(id: $id) { states(first: 100, after: $after) { nodes { id name type } pageInfo { hasNextPage endCursor } } } }
```

Every issue read selects the same fragment. Its nested connections are fetched 20 at a time; when one reports another page, finish it with a per-issue query for that field (`labels`, `children`, or `inverseRelations`, selecting what the fragment selects for it) at `first: 50`:

```graphql
fragment IssueFields on Issue {
  id identifier description
  team { id }
  state { id name type }
  labels(first: 20) { nodes { name } pageInfo { hasNextPage endCursor } }
  children(first: 20) { nodes { identifier } pageInfo { hasNextPage endCursor } }
  inverseRelations(first: 20) { nodes { type issue { identifier } } pageInfo { hasNextPage endCursor } }
}
```

```graphql
query($id: String!) { issue(id: $id) { ...IssueFields } }
```

Issues of a team in given statuses (`$states` is the list of status ids), 25 per page:

```graphql
query($team: ID!, $states: [ID!], $after: String) { issues(first: 25, after: $after, filter: { team: { id: { eq: $team } }, state: { id: { in: $states } } }) { nodes { ...IssueFields } pageInfo { hasNextPage endCursor } } }
```

Issues of a project, 25 per page. The Action runs it once per project of this repository: the home project, then each folder project named by a usable folder file tracked in its checkout (listed with `git ls-files ':(glob)**/linear-project.md'`), each id listed once, and it uses the union of the listings. It does not use one `in` filter, because an id that Linear does not return matches nothing there, and the Action has to tell a missing project from an empty one. A not-found error, a null `project`, or `trashed: true` (Linear keeps a deleted project in the trash for 30 days) means Linear has no such project, which is not an outage: for a folder project the run records `folder project not found: <path>` and goes on, and for the home project it stops with `run stopped: home project not found`:

```graphql
query($id: String!, $after: String) { project(id: $id) { trashed issues(first: 25, after: $after) { nodes { ...IssueFields } pageInfo { hasNextPage endCursor } } } }
```

This repository's open to-spec parents on the team, wherever they sit, 25 per page. `$needle` is this repository's `Spec:` permalink prefix, `Spec: https://github.com/<owner>/<name>/blob/`, matched without regard to case as the to-spec parent test compares it. The match is a substring test, so the Action still applies the full to-spec parent test to each issue returned:

```graphql
query($team: ID!, $needle: String!, $after: String) { issues(first: 25, after: $after, filter: { team: { id: { eq: $team } }, state: { type: { nin: ["completed", "canceled"] } }, description: { containsIgnoreCase: $needle } }) { nodes { ...IssueFields } pageInfo { hasNextPage endCursor } } }
```

Read whether the app can see the team (a not-found or forbidden error, or a null `team`, means it cannot):

```graphql
query($id: String!) { team(id: $id) { id } }
```

### Issue history

The issue's status changes. `createdAt`, `fromState`, and `toState` on `IssueHistory` give each status change (confirmed live on 2026-11-17). Linear merges consecutive status changes by the same actor into one entry, whose `createdAt` is the first change and whose `updatedAt` is the last. Entries with a null `toState` changed something else and are dropped; date each of the rest by the later of `createdAt` and `updatedAt` (by `createdAt` when `updatedAt` is null), keep `createdAt` as the time a merged entry's changes began, and sort them oldest first by that date:

```graphql
query($id: String!, $after: String) { issue(id: $id) { history(first: 50, after: $after) { nodes { createdAt updatedAt fromState { id name type } toState { id name type } } pageInfo { hasNextPage endCursor } } } }
```

### PR attachments

An issue's attachments, which carry Linear's GitHub PR links and the Action's path records alike:

```graphql
query($id: String!, $after: String) { issue(id: $id) { attachments(first: 50, after: $after) { nodes { url title subtitle metadata } pageInfo { hasNextPage endCursor } } } }
```

A PR attachment's `url` is the pull request URL (`https://github.com/<owner>/<repo>/pull/<number>`). The client reads the PR's state from `metadata.status` and its merge time from `metadata.mergedAt`. Both keys are unconfirmed: they are the client's `PR_ATTACHMENT_FIELDS`, listed as open in the spec until checked against a live attachment, and nothing else reads those keys. Confirm them against a live attachment before relying on them.

### Client-credentials token

The Action requests its token at the start of each run, and once more after a 401:

```bash
LINEAR_TOKEN=$(curl -s https://api.linear.app/oauth/token \
  -d grant_type=client_credentials \
  -d scope=read,issues:create \
  -d client_id="$LINEAR_CLIENT_ID" \
  -d client_secret="$LINEAR_CLIENT_SECRET" | python3 -c 'import json,sys; print(json.load(sys.stdin)["access_token"])')
[ -n "$LINEAR_TOKEN" ] && echo "token received"
```

The token stays in the shell variable; never echo it or run this where output is logged.

- POST `https://api.linear.app/oauth/token` as `application/x-www-form-urlencoded`, with `grant_type=client_credentials` and the scope exactly `read,issues:create`. The credentials go either as the form parameters `client_id` and `client_secret` (the client sends form parameters) or as HTTP Basic (`-u "$LINEAR_CLIENT_ID:$LINEAR_CLIENT_SECRET"`, which Linear's OAuth documentation allows). The values come from the environment or the secret store; never write a real or example secret into a file, a command line shared with others, or job output.
- The reply carries `access_token`. The token lasts 30 days and there is no refresh token: request a new one rather than refreshing.
- The app must be installed once (the plugin's guide, "Linear OAuth app"): a client-credentials app that was never installed cannot read a private team, and `team(id:)` answers `Entity not found: Team`.
- Revoking at the end of a run uses `https://api.linear.app/oauth/revoke` with the form parameter `token=<access_token>` and the header `Authorization: Bearer <access_token>`, as the client sends it. It revokes a client-credentials token (confirmed live on 2026-11-17: the token kept working for a few seconds, then returned 401); the Action treats a refusal as nothing to do.

### Path record

A repository's part of an issue that spans repositories is kept on the issue as an attachment whose `url` is `https://github.com/<owner>/<repo>/actions/workflows/status-action.yml`. The client relies on writing the same URL on the same issue again replacing the record; that is unconfirmed against a live workspace, as is whether the `issues:create` scope covers attachment create and update. To find every issue that carries a record from one repository, query by that URL, 25 per page:

```graphql
query($url: String!, $after: String) { attachmentsForURL(url: $url, first: 25, after: $after) { nodes { issue { ...IssueFields } } pageInfo { hasNextPage endCursor } } }
```

Deduplicate by issue `id`; an attachment with no issue is skipped. To read the records on one issue, use the issue-attachments query under "PR attachments" and keep the nodes whose `url` ends in `/actions/workflows/status-action.yml`. A record's `metadata` is `{ schema, status, atLastStep, noPart, writtenAt }` (`schema` is `1`; `writtenAt` is the writer's UTC run time and the attachment's own `updatedAt` is never used), its `title` is `Promotion path: <owner>/<repo>`, and its `subtitle` is the status, `no step reached`, or `no part`.

### Status Action writes

The Action writes only statuses, path records, and the Ready for Dev line. Every mutation's `success` is checked. A status write is read back, and a status that differs from the target is reported as `status changed during write: <ID> (now <status>)`. A description write is read back, and a description that does not carry the Ready for Dev tick is reported as `Ready for Dev not recorded: <ID> (description changed during write)`. A path record write is checked for `success` only; it is not read back.

Set a status, then read it back:

```graphql
mutation($id: String!, $state: String!) { issueUpdate(id: $id, input: { stateId: $state }) { success } }
```

```graphql
query($id: String!) { issue(id: $id) { state { id name type } } }
```

Set a description (the Ready for Dev tick), then read it back; send the whole new text:

```graphql
mutation($id: String!, $description: String!) { issueUpdate(id: $id, input: { description: $description }) { success } }
```

```graphql
query($id: String!) { issue(id: $id) { description } }
```

Write a path record. `input` is `{ "issueId": "<issue id>", "url": ..., "title": ..., "subtitle": ..., "metadata": ... }` as described under "Path record". The client relies on Linear replacing the attachment that already has the same `url` on the issue; that replacement is unconfirmed (see "Path record"). So is whether the `issues:create` scope allows creating and updating an attachment; if it does not, the app needs `write`, which widens what a leaked secret allows. The client checks `success` and reads nothing back:

```graphql
mutation($input: AttachmentCreateInput!) { attachmentCreate(input: $input) { success } }
```

A GraphQL error comes back with a 4xx status and an `errors` array. The client reads a missing record as a message containing `entity not found` or the code `ENTITY_NOT_FOUND`, and a refused one as `forbidden` in the message, the code `FORBIDDEN`, or the extension type `forbidden`. These error shapes are unconfirmed against a live workspace.

### Loops

Linear Loops can write issue statuses with no person starting them. Validation lists the loops that might write path statuses, so a human can check them against the promotion path. Read them from the team and from the organization (`Team.loops` and `Organization.loops` return loop `WorkflowDefinition`s, per the plugin's research note of 2026-10-30):

```graphql
query($id: String!) { team(id: $id) { loops { nodes { id name enabled triggerType team { id key } } } } }
```

```graphql
query { organization { loops { nodes { id name enabled triggerType team { id key } } } } }
```

The field names `loops` on `Team` and `Organization` come from the schema (`WorkflowTriggerType` lists `chat, cycle, document, initiative, issue, project, pullRequest, release, schedule, team, webhook`). The selection above, `enabled`, `triggerType`, and `team { id key }` beyond `id name`, is unconfirmed: validation needs each loop's triggers, team, and instructions to judge whether it could write path statuses, so check the field names against the schema and add the ones that carry the instructions before relying on this query. The connection arguments and page shape are unconfirmed too. Treat a failed read as "loops unknown", not as "no loops".

## Notes

- Escape the JSON when embedding GraphQL in `-d`; prefer a heredoc into a variable, or `--data @file`.
- Rate limits are generous for this workflow's volume; on a 429, wait and retry once, then fall back per the access ladder.
- The `branchName` field on an issue is the Linear-formatted branch name; use it verbatim for the feature branch.
- Older list recipes use `first: 100` without explicit paging; Lifecycle reads includes paging. When a team may exceed that, add `pageInfo { hasNextPage endCursor }` to the selection and repeat with `after: "<endCursor>"` until `hasNextPage` is false.
- `Lands in:` lines in this repository's projects, for the audit's `Lands-in lines / project` row (the plugin's reference `settings-validation.md`): the description filter `description: { containsIgnoreCase: "Lands in: " }` inside the project filter, read a page of 100 at a time with `after: "<endCursor>"` while `hasNextPage` is true. The filter matches a substring without regard to case, so parse each match's line client-side, as the status Action's `Spec:` filter is followed by the full to-spec parent test.

```graphql
query { issues(first: 100, filter: { team: { id: { eq: "TEAM_ID" } }, project: { id: { in: ["PROJECT_ID", "FOLDER_PROJECT_ID"] } }, description: { containsIgnoreCase: "Lands in: " } }) { nodes { identifier description state { name type } project { id } parent { identifier description } } pageInfo { hasNextPage endCursor } } }
```
