# Example contract excerpt: Powertrain

A hosted-service repository (here called Powertrain) with release tracking on. Team, project, status, and issue identifiers are illustrative; the status list and issue shape stand in for what setup or migration reads from the real team, and the stage mapping is a proposal for the user to confirm in `docs/examples/powertrain-release-migration.md`, not a record of settings that exist. Only the sections completion scope touches are shown; the rest of the contract is the template verbatim.

## Where issues live

- Team: `PWR` (id `33333333-3333-4333-8333-333333333333`)
- Project: `Powertrain` (id `44444444-4444-4444-8444-444444444444`); both values are required.
- Shared with other repositories: `no`
- Also works issues from: none
- GitHub integration installed: `true`
- Repository property: team `linear-team`, project `none`
- API key variable: `LINEAR_API_KEY`

## Completion scope and release stages

- Release tracking: `on`

Every issue has one completion scope. **Implementation** is the default: the issue completes when its verified change is merged, required review is satisfied, and the completion comment is posted. **Release** scope means the issue completes only when the promised change is deployed to its final target and accepted there; it is declared by the `scope:release` label and nothing else.

### Stage mapping

An illustrative status list of the kind setup reads: Backlog (backlog), Todo (unstarted), In Progress, In Review, Ready, Needs Human (started), Done (completed), Canceled, Duplicate. Proposed mapping, with the category each row would have:

| Stage | Meaning | This team's status |
|---|---|---|
| Ready for Dev | implementation complete, nothing deployed | `Ready for Dev` (unstarted, create; or reuse `Ready` if its current meaning is "merged, awaiting deployment": decision 1 in the migration plan) |
| Dev Acceptance | deployed to shared-dev, acceptance pending | `Dev Acceptance` (started, create) |
| Ready for Production | shared-dev accepted, production pending | `Ready for Production` (started, create) |
| Production Acceptance | deployed to production, client verification pending | `Production Acceptance` (started, create) |
| Done | production accepted | `Done` (completed, existing) |

- Scope label: `scope:release` (no override)
- Release owner: `<release owner>` (a Linear user name; decision 2)
- Production authorization: `<release owner>` (decision 3; the named authority records the authorization on the issue before a production deployment)

### Entry evidence

As in the template. For Powertrain, deployment evidence names the hosted project and environment (shared-dev or production) and the image or commit deployed; acceptance evidence names the operator or client who verified and which runbook items were checked.

```markdown
## Release evidence

- [ ] Ready for Dev: PWR-203, PWR-204, PWR-205, PWR-206 closed with merged PRs
- [ ] Dev Acceptance: deployed <sha> to shared-dev (<url>) <date> by <run>, link
- [ ] Ready for Production: accepted on shared-dev by <who> <date>, checked <runbook items>, link; authorized by <release owner>, link
- [ ] Production Acceptance: deployed <sha> to production (<url>) <date> by <run>, link
- [ ] Done: client verification by <who> <date>, checked <what>, link
```

### Closure route and feature pattern

As in the template. Applied to the kind of tree such a repository has:

- `PWR-201` (a protected write-operations feature) reached Done through its implementation sub-issues' PRs while deployment and client verification were still outstanding. It stays Done: history is not reclassified. Its outstanding release work is tracked on the open release issues below, which the Document preface and orientation name.
- `PWR-186` (a hosted read-only service) already carries per-release sub-issues: `PWR-192` (release 1: shared-dev deployment, In Review), `PWR-194` (release 3: production promotion, Todo), `PWR-195` (release 4: activation after pilot acceptance, Todo). Under this contract those sub-issues take the `scope:release` label with a release target each (`PWR-192` ends at Dev Acceptance; `PWR-194` and `PWR-195` end at Done), and implementation issues `blocks` them. PRs reference them with `Related to`, never `Fixes` or `Part of`.
- A new feature gets one release-scope parent with the full ladder, or one release-scope sub-issue per environment, whichever the plan prefers; both are valid here.

### Team settings while release tracking is on

Required, changed by a human, never by a skill: parent auto-close off, sub-issue auto-close off, inactivity auto-close off, and no pull request or commit automation event landing in `Ready for Dev`, `Dev Acceptance`, `Ready for Production`, or `Production Acceptance` on any target branch. On a one-row path, the default merge-to-Done rule stays for implementation issues; a multi-row path replaces it with the rule in "Promotion path".
