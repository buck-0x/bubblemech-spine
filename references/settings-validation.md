# Linear settings validation

Read with `validate-linear-settings`. These are audit queries, not provisioning recipes. Ordinary sessions still use the contract's access ladder and trust its configuration.

## Expectations and results

Use explicit repository policy first, including existing label/state mappings and linked instructions. For the overridable recommendations below, use the plugin default only when no explicit expectation exists. Quote an override's source and evaluate that check against it. An override for parent auto-close does not override child or inactivity auto-close. Ambiguous policy is `UNVERIFIED`, not an invented default. When the contract's `Release tracking` is `on`, its Completion scope section makes all three auto-close expectations required: a mismatch is `FAIL`, not `WARN`, and a contract that also explicitly permits one of them is a policy conflict reported `UNVERIFIED` with the contract named as the next step.

| Check / scope | Required invariant or default expectation | Evidence and interpretation |
|---|---|---|
| Contract / local | Real team ID/key and project ID/name; boolean GitHub integration setting | Missing, `none`, or template placeholders fail; no automatic migration. |
| Team / workspace | ID resolves to the configured key and an active team in the authenticated workspace | An archived/retired team or key mismatch fails. An inaccessible or unresolved lookup is unverified, not proof of deletion. |
| Project / workspace | Configured ID resolves to a non-archived project | A renamed project with the same ID warns about the stale name; an archived project fails. An inaccessible or unresolved lookup is unverified. Team association is the next row. |
| Team / project | The contract's team is among the configured project's teams; the team is derived from the project | Compare IDs after paging `project.teams`. Not among them fails: the contract is wrong for Linear (for example after a team move); name the project's teams and the next step, `migrate-linear-tracking`, which proposes the Team line rewrite. A project on several teams that include the contract's passes. An unresolved project leaves this unverified. |
| Labels / team and workspace | Applicable `agent` and five triage roles from the contract | Default triage names: `needs-triage`, `needs-info`, `ready-for-agent`, `ready-for-human`, `wontfix`. Honor overrides and explicit workflow exceptions. Include workspace/inherited labels; only active, applicable non-group labels qualify. Resolve by configured ID when provided; ambiguous names are unverified. Wayfinder labels provisioned on demand are not setup failures merely because absent. |
| Workflow / team | Every configured role resolves to an active effective state; Needs Human has type `started` | Default Todo: `unstarted`; In Progress and In Review: `started`; Done: `completed`. Honor mapped names. Inherited states count when effective for this team. A missing required role or wrong category fails; don't invent a replacement. |
| Extra work projects / team | Every project on the contract's `Also works issues from` line resolves by ID to a non-archived project on the configured team | Resolve each with `AuditProject` and page its teams. Archived, unresolved after a complete authorized read, or not on the configured team fails; nothing is ever created there, but orientation would list the wrong work. A renamed project with the same ID warns about the stale name. An inaccessible lookup is unverified. Absent line or `none`: `N/A`. When `Team / project` fails, also check each extra against the project's teams, which the corrected Team line will name: one not on them is a split `WARN` (`off the project's team`) whose next step is `migrate-linear-tracking`, which proposes removing it. List the declared extras in the report header. |
| Release tracking / local | `Release tracking` line reads `on` or `off`; with `on`, every mapped stage names a status and a scope label is named | An absent section is `off`. A mapped row reading a name not on the team fails below; `none` rows are unmapped stages, not failures. |
| Scope label / team and workspace | With release tracking on: the configured scope label (default `scope:release`) is an active, applicable label | Same applicability rules as the triage labels. Off: `N/A`. |
| Stage states / team | With release tracking on: every mapped stage resolves to an active effective state whose type is `unstarted` or `started`; Done resolves to `completed` | A mapped stage in a `completed` or `canceled` category fails: unfinished release work must stay non-completed. Off: `N/A`. |
| Git automation into stages / team and target branch | With release tracking on: no effective rule for any event or target branch lands in a mapped stage status | A rule into a stage would infer deployment or acceptance from Git events; FAIL. Off: informational. |
| Release automations / team | With release tracking on: manual check that no Linear Releases automation moves issues into Done or a stage without the contract's evidence | The inspected schema exposes no documented read field; report `UNVERIFIED — manual verification required: Settings > Team > Workflows & automations > Release automations`. Off: `N/A`. |
| Inactivity auto-close / team | **Default: disabled** | `autoClosePeriod: null` means disabled per schema. A positive period enables it; include period and `autoCloseStateId`. Do not treat an absent/error field or an undocumented value such as zero as disabled. |
| Parent auto-close / team | **Default: false** | `autoCloseParentIssues`; parent closure can precede the parent work's completion checks. Null is unverified unless the current schema documents its effective meaning. |
| Child auto-close / team | **Default: false** | `autoCloseChildIssues`; closing a parent can otherwise mark unfinished children complete. Null is unverified unless documented. |
| Auto-archive / team | Informational unless repository policy sets an expectation | Report `autoArchivePeriod` separately; it is not inactivity auto-close. A value alone is not a policy violation. |
| Git attachment format / authenticated account | **Default: `Title+Repository`** | A viewer preference for displaying GitHub/GitLab attachments. Read only when a supported field and value semantics are verified; otherwise manual verification is required. |
| Branch template / workspace; generated branch / scoped issue | Complete issue identifier plus any repository structure/prefix | Inspect `Organization.gitBranchFormat` and an existing scoped issue's `branchName`. Null format selects Linear's default. See Branch naming below. |
| GitHub integration / repository | Coverage agrees with the contract's boolean | Team automation rules or a workspace integration record alone do not prove repository coverage. Require current repository-specific evidence or mark unverified. |
| Team / repository property | With the contract's `Repository property` line naming a team property: its value on this repository names the contract's team (key, name, or id, compared case-insensitively). A named project property is a split row: its value names the contract's project (name or id) | Read with `gh` per "Repository property" below. A different value warns, and its next step follows the `Team / project` verdict: when that row passes, the property is stale (an organization administrator, or a repository administrator where the property allows it, updates it); when it fails and the value names one of the project's teams, the contract is stale (`migrate-linear-tracking`); when it fails and the value names none of them, both need review. No line or `none`, no GitHub `origin`, a personal-account owner, a fork, the property absent from the schema, or no value: `N/A` with the reason. `gh` missing or signed out: `UNVERIFIED` with the exact next step. Any other HTTP failure, or a multi-select value with several entries: `UNVERIFIED`. The property alone never fails the audit. |
| PR automations / team and target branch | With integration true: `review` routes to mapped In Review, `merge` to mapped Done; respect explicit documented routes | Resolve effective rules below. With integration false, automatic transitions are `N/A` for the manual route, not missing-automation failures. Manual workflow states still need validation. An unclear integration value leaves the route unverified. |

Results:

- `PASS`: verified match, naming its source. Manual confirmation can satisfy a check but is labeled **manual**, never GraphQL-verified.
- `FAIL`: confirmed mismatch against a required invariant or an explicit repository expectation.
- `WARN`: mismatch against an overridable plugin default, stale display name, or documented risk without an explicit prohibition. A default is a recommendation, not authority to change team settings.
- `UNVERIFIED`: absent/partial/ambiguous evidence or policy. Include the reason and exact next step.
- `N/A`: a check does not apply; include why. An unavailable API field is never N/A.

Report all rows; split combined rows when their parts have different results. When `Team / project` fails, the team-scoped rows (labels, workflow and stage states, Git automation into stages, release automations, auto-close, PR automations) describe the contract's team rather than the project's: say so in their evidence. When the project has a single team, also evaluate those rows on it as split rows marked `(project's team)`, so what migration must remap shows before it runs, and repeat the audit after migration rewrites the Team line. Overall: **FAIL** if any failure exists; otherwise **INCOMPLETE** if any applicable check is unverified; otherwise **WARN** if warnings remain; otherwise **PASS**. Informational auto-archive has no effect unless an explicit expectation exists. A FAIL summary still lists outstanding unverified checks.

Format: `Check / scope | Expected (source) | Actual (evidence) | Result | Next step`. Header: repository, observation time, authenticated viewer/workspace, configured team/project, and audited target branches. Evidence identifies query/field and entity ID or a manual source; keep response dumps and credentials out of the report.

The header also names each repository property the contract lists, with the value observed or the reason there is none (`N/A` or `UNVERIFIED`, as in its row).

## GraphQL requests

Use `https://api.linear.app/graphql`. Prefer an existing read-capable GraphQL tool; otherwise use `LINEAR_API_KEY` from the environment with the `Authorization` header directly, without `Bearer`. Respect a repository's explicit API restrictions. Existing MCP issue tools are not evidence that raw GraphQL is available; never mine their tokens. No credentials or forbidden access: finish local checks and mark live checks unverified.

For curl, prepare a temporary JSON body with `query`, `operationName`, and `variables` using a JSON serializer; do not interpolate names into query strings. The body contains no credential. With shell tracing disabled, the request is:

```bash
curl --silent --show-error --max-time 30 \
  --output "$audit_response" --write-out '%{http_code}' \
  --header 'Content-Type: application/json' \
  --header "Authorization: $LINEAR_API_KEY" \
  --data-binary "@$audit_request" https://api.linear.app/graphql
```

`audit_request` and `audit_response` are temporary paths outside the repository, not filenames containing secrets. Inspect curl's exit status, HTTP status, parsed JSON `errors`, and required `data` fields. HTTP 200 is insufficient. A partial error invalidates affected fields, not independently established evidence. An authentication failure leaves live checks unverified; a rate limit or outage ends affected reads with a retry suggestion rather than an unbounded loop. Never log headers, use verbose curl, or dump environment variables.

The query documents below run separately, with JSON variables. For each paginated connection, begin with `after: null`, append pages using its own `pageInfo.endCursor`, and continue until `hasNextPage` is false. A failed page, repeated/missing cursor, or incomplete result leaves absence/uniqueness unverified. No issue sweep is required.

### Schema and identity

Inspect `Query`, `Organization`, `Team`, `Project`, `IssueLabel`, `WorkflowState`, `GitAutomationState`, `GitAutomationTargetBranch`, `Issue`, `UserSettings`, and `User` using this query, one type per request. Confirm needed arguments/types and settings descriptions, following relevant returned types when necessary. If introspection is unavailable, try documented read queries in small groups and retain unverified results for unsupported fields. Never infer a private preference key or enum encoding.

```graphql
query AuditType($name: String!) {
  __type(name: $name) {
    name description
    fields(includeDeprecated: true) {
      name description isDeprecated
      type { kind name ofType { kind name ofType { kind name } } }
      args { name type { kind name ofType { kind name } } }
    }
    enumValues { name description }
  }
}
```

```graphql
query AuditIdentity {
  viewer { id name }
  organization { id name }
}
```

### Contract identities and metadata

```graphql
query AuditTeam($teamId: String!) {
  team(id: $teamId) { id key name archivedAt retiredAt organization { id } }
}
```

```graphql
query AuditProject($projectId: String!, $after: String) {
  project(id: $projectId) {
    id name archivedAt
    teams(first: 100, after: $after) {
      nodes { id key name }
      pageInfo { hasNextPage endCursor }
    }
  }
}
```

```graphql
query AuditTeamLabels($teamId: String!, $after: String) {
  team(id: $teamId) {
    labels(first: 100, after: $after, includeArchived: true) {
      nodes { id name archivedAt isGroup team { id } inheritedFrom { id } }
      pageInfo { hasNextPage endCursor }
    }
  }
}
```

```graphql
query AuditWorkspaceLabels($after: String) {
  organization {
    labels(first: 100, after: $after, includeArchived: true) {
      nodes { id name archivedAt isGroup team { id } }
      pageInfo { hasNextPage endCursor }
    }
  }
}
```

```graphql
query AuditStates($teamId: String!, $after: String) {
  team(id: $teamId) {
    inheritWorkflowStatuses
    states(first: 100, after: $after, includeArchived: true) {
      nodes { id name type archivedAt team { id } inheritedFrom { id } }
      pageInfo { hasNextPage endCursor }
    }
  }
}
```

Deduplicate applicable labels by ID across responses. Treat inherited states/labels returned for the team as candidates; use inheritance metadata to resolve their effective identity. If the API does not establish applicability or mappings uniquely, report the ambiguity rather than rejecting all inherited objects or choosing a similarly named object from another team.

### Auto-close

```graphql
query AuditAutoClose($teamId: String!) {
  team(id: $teamId) {
    autoClosePeriod autoCloseStateId
    autoCloseParentIssues autoCloseChildIssues autoArchivePeriod
  }
}
```

Run only supported fields; split unsupported fields out and retain their unverified findings. Observe the null distinctions in the matrix. An explicit override may, for example, allow parent auto-close while leaving the other two expectations disabled.

### PR automations

```graphql
query AuditGitAutomations($teamId: String!, $after: String) {
  team(id: $teamId) {
    gitAutomationStates(first: 100, after: $after) {
      nodes {
        id event archivedAt
        state { id name type archivedAt }
        targetBranch { id branchPattern isRegex archivedAt }
      }
      pageInfo { hasNextPage endCursor }
    }
  }
}
```

The current event enum is `draft`, `start`, `review`, `mergeable`, `merge`. Confirm semantics from the current schema. Record configured events, including an unexpected early transition to a terminal state that could bypass repository completion policy. With release tracking on, also compare every effective rule's state against the contract's mapped stage statuses; any match is the stage-automation FAIL above. Linear's automation is a team and target-branch setting (verified against [Linear's GitHub docs](https://linear.app/docs/github), 2026-10-22) and cannot distinguish an implementation issue from a feature, so this check is about where rules land, not which issues they touch. Do not require draft/start/mergeable automation without an explicit policy.

For each relevant PR **target** branch (not the issue's source branch) and event:

1. Ignore archived rules and archived target patterns. With `isRegex: false`, compare the pattern as an exact branch name, not a glob. With `isRegex: true`, require a confidently established match; unsupported regex semantics or conflicting matching rules are unverified.
2. A matching target-specific rule overrides the default for that event. Its `state: null` explicitly means **no action**, even when a default has a state. If no target-specific rule applies, use the rule with `targetBranch: null`.
3. Compare the effective state ID to the mapped expected state, checking category and archive status too. Complete reads with no applicable rule, or an explicit no-action rule, fail when the contract requires that automatic transition. Missing pages or unresolved precedence cannot establish the effective rule.

Local remote metadata and policy establish repository/target scope; don't guess `main`. A workspace integration record is only supporting evidence. Introspect for supported repository-coverage fields if available; otherwise list integration coverage separately as `UNVERIFIED — confirm this repository in Linear's GitHub integration settings`. Existing attachments do not prove current coverage. Team-rule validation can succeed while coverage stays unverified. With integration false, report observed rules as context without assuming they affect this repository.

### Branch naming

```graphql
query AuditBranchFormat {
  organization { gitBranchFormat }
}
```

```graphql
query AuditBranchSample($teamId: ID!, $projectId: ID!) {
  issues(first: 1, filter: {
    team: { id: { eq: $teamId } }, project: { id: { eq: $projectId } }
  }) {
    nodes { id identifier branchName team { id } project { id } }
    pageInfo { hasNextPage endCursor }
  }
}
```

One existing, in-scope sample suffices; do not page through issues just to audit names. Alternatively use a user-supplied scoped issue with the existing issue lookup recipe. No sample leaves generated-branch verification unverified; do not create a probe issue.

Inspect the template against current documented template variables (the schema documents `{issueIdentifier}` and `{issueTitle}`). A non-null template that clearly omits the identifier fails the identifier invariant. Unknown template syntax leaves template interpretation unverified; the generated sample is independent evidence. A null template uses Linear's default; evaluate its generated output rather than failing the null.

Check the sample as a valid Git branch with `git check-ref-format --branch`, passing its value as data, never evaluating it as shell code. Require the exact issue identifier case-insensitively with boundaries: `ENG-12` cannot match `ENG-123` or `XENG-12`. For identifier `ENG-12`, a suitable escaped pattern is `(?i)(^|[^a-z0-9])eng-12(?=$|[^a-z0-9])`. Apply any additional repository prefix/structure literally according to its policy; `brad/eng-12-short-title` is an example, not a plugin-wide username. Report separately when Linear's generated name conflicts with a required repository prefix even though the identifier is valid. Accepting `branchName` verbatim at work time does not establish that its configured structure is correct.

### Git attachment format

This is the authenticated user's **Code & reviews > Git attachment format** preference, with display choices `Title` and `Title+Repository`. It is distinct from Git linkback comments, issue descriptions on PRs, and the title/metadata of an individual attachment.

The published schema inspected on 2026-10-03 contains no documented read field for this preference. Use the schema probe to look for a supported viewer/settings field and follow its type only when its meaning is documented. If available, query just that field and interpret its documented values. Otherwise return `UNVERIFIED — manual verification required: Account settings > Code & reviews > Git attachment format; expected Title+Repository` (or the repository override). Never invent a field, integer flag, or private endpoint; never use a mutation as a getter. A human-provided value can be evaluated with evidence labeled manual and tied to the named account.

## Repository property

Run only when the contract's `Repository property` line names a property other than `none`; setup and migration use the same reads for their defaults, without the audit's results. `gh` is the only access path; there is no token fallback. Every call is a read: never pass `--method` (`-X`) with anything but `GET`, and never pass `-f`, `-F`, `--raw-field`, `--field`, or `--input`, each of which makes `gh api` send a write. Never print `gh auth token`, request headers, or the environment. For a GitHub Enterprise Server host, add `--hostname <host>` to each `gh api` call.

1. **Repository.** `git remote get-url origin`. No `origin`: `N/A: no GitHub origin`, and nothing below runs. Otherwise take `<host>` and `<owner>/<repo>` from the URL, in either the `git@<host>:<owner>/<repo>.git` or the `https://<host>/<owner>/<repo>.git` form. A host other than `github.com` is treated as GitHub Enterprise Server only when `gh auth status --hostname <host>` succeeds; otherwise, `gh` installed or not, it is `N/A: no GitHub origin`.
2. **CLI and sign-in.** `command -v gh` finds nothing: `UNVERIFIED`, next step "install the GitHub CLI (https://cli.github.com), then run `gh auth login`". `gh auth status --hostname <host>` exits non-zero: `UNVERIFIED`, next step "run `gh auth login --hostname <host>`".
3. **Owner type and fork.**

   ```bash
   gh api repos/<owner>/<repo> --jq '{fork: .fork, owner_type: .owner.type}'
   ```

   Observed: `{"fork":false,"owner_type":"Organization"}` for an organization repository and `{"fork":false,"owner_type":"User"}` for a personal-account one. `owner_type` `User`: `N/A: custom properties are organization-only`. `fork` `true`: `N/A: fork; property values belong to the upstream repository`. HTTP 404 (the repository is not visible to this account) or any other failure: `UNVERIFIED` with the status.
4. **Schema.**

   ```bash
   gh api orgs/<owner>/properties/schema
   ```

   A JSON array of definitions, `[]` when the organization defines none. Observed for an organization defining one property:

   ```json
   [{"property_name":"linear-team","url":"https://api.github.com/orgs/<org>/properties/schema/linear-team","source_type":"organization","value_type":"string","required":false,"description":"The Linear team that is associated with this repository.","values_editable_by":"org_and_repo_actors","require_explicit_values":false}]
   ```

   GitHub also documents `default_value` and `allowed_values` (null for a free string); `value_type` is one of `string`, `single_select`, `multi_select`, `true_false`, `url`. The configured name absent from the array: `N/A: organization defines no <name> property`. HTTP 404 here after step 3 read an organization repository means this account is not an organization member, which GitHub requires for reading the schema: continue with step 5 and name `schema unreadable` in the reason.
5. **Values.**

   ```bash
   gh api repos/<owner>/<repo>/properties/values
   ```

   A JSON array of `{"property_name": ..., "value": ...}` objects for the properties set on this repository. Observed: `[]` for a repository with none set, including one whose organization defines `linear-team`; string values such as `{"property_name":"ownership-type","value":"Team"}` on a public organization repository. The organization-wide listing (`orgs/<org>/properties/values`) reports unset properties as `"value":null`; treat absence and `null` alike: `N/A: no <name> value on this repository`. A string value (types `string`, `single_select`, `url`) is the observation. A `multi_select` array with one entry uses that entry; with several, `UNVERIFIED: ambiguous value`.

Observed on 2026-10-26 with `gh` 2.101.0 signed in as an organization member: a personal-account repository returned HTTP 404 from step 5 and from step 4 for the account's own name; an organization the account does not belong to returned HTTP 404 from step 4; an invalid token made `gh api` exit 1 with `Bad credentials`. No organization repository with a `linear-team` value set was available, so a set value's shape is the documented one plus the populated string values above.

Compare a team value case-insensitively with the contract team's key, its name (from `AuditTeam`), and its id; a project value with the contract project's name and id. Never dump full responses into the report.

## Sources

- [GraphQL API and error handling](https://linear.app/developers/graphql), [pagination](https://linear.app/developers/pagination), and the [public schema](https://raw.githubusercontent.com/linear/linear/master/packages/sdk/src/schema.graphql).
- [Issue status / auto-close](https://linear.app/docs/configuring-workflows) and [parent/sub-issue automations](https://linear.app/docs/parent-and-sub-issues).
- [Code & reviews / Git attachment format](https://linear.app/docs/code-and-reviews).
- [GitHub integration: magic words, PR automations, branch rules](https://linear.app/docs/github) and [Releases](https://linear.app/docs/releases).
- [GitHub custom properties REST API](https://docs.github.com/en/rest/orgs/custom-properties) (schema reads need organization membership; values need repository read access), read 2026-10-26.
