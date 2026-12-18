# Example contract excerpt: simple repository

A library or tooling repository with no deployment. Only the sections that completion scope touches are shown; the rest of `docs/agents/issue-tracker.md` is the template verbatim. Identifiers are illustrative.

## Where issues live

- Team: `ENG` (id `11111111-1111-4111-8111-111111111111`)
- Project: `widget-lib` (id `22222222-2222-4222-8222-222222222222`); both values are required.
- Shared with other repositories: `no`
- Also works issues from: none
- GitHub integration installed: `true`
- Repository property: team `linear-team`, project `none`
- API key variable: `LINEAR_API_KEY`

## Completion scope and release stages

- Release tracking: `off`

Every issue is implementation scope: it completes when its verified change is merged, required review is satisfied, and the completion comment is posted. The `scope:release` label is not provisioned; the Stage mapping table keeps its `none` rows and this section is inert until setup or migration turns it on.

| Stage | Meaning | This team's status |
|---|---|---|
| Ready for Dev | implementation complete, nothing deployed | `none` |
| Dev Acceptance | deployed to dev, acceptance pending | `none` |
| Ready for Production | dev accepted, production pending | `none` |
| Production Acceptance | deployed to production, acceptance pending | `none` |
| Done | production accepted | `Done` |

What this means day to day:

- A PR lists `Fixes ENG-142` for each ticket it completes and `Part of ENG-140` for the plan's parent; Linear moves them through In Review and Done.
- Documentation and tooling tickets complete the same way; nothing asks for deployment evidence.
- Retirement runs when the parent reaches Done; no release obligations exist to name in the Document preface.
