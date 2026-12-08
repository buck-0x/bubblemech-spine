# Cross-repository parents: validation record

This file records the checks behind `docs/specs/2026-12-05-cross-repo-parents-and-home-sweep-design.md`, built from `docs/plans/2026-12-08-cross-repo-parents-and-home-sweep.md`. Each entry says how its answer was established: a live read, a live write, documentation with the date read, a code read, or `unverified`. No workspace, team, or issue is named: "team A (granted)" and "team B (not granted)" stand for the two teams a check needs.

The build of 2026-12-08 ran without Linear access by your human partner's instruction: it sent no Linear request and called no Linear tool. Every check of the plan's Tasks 1 to 4 is therefore recorded below as not run, with what it still needs. The spec's own record of the checks run on 2026-12-05 stays in its "Open before building" section.

## Open before building

### Item 8: what an app token reads on a team the app is not granted (plan Task 1)

- **How established:** `unverified`. Not run in this build.
- **Answer so far:** none. The script's handling of each possible answer is pinned against stubs by `tests/test_status_action_run.py` (`CrossRepositoryParentTests`) and `tests/test_status_action_linear.py`: a sub-issue read as not found is skipped, and a refused read fails the parent as `Linear unavailable: <ID>`.
- **Still to run:** with a live workspace, a workspace admin who installs a client-credentials app on team A only, and your human partner's go-ahead for this check by name: on team A a scratch parent and a second scratch issue; on team B a scratch sub-issue of that parent and a scratch issue that blocks the second issue; all four created at Canceled. With the app's token make three reads: the parent's `children` list (is the team B sub-issue in it?); the team B sub-issue by identifier (null or `Entity not found`, or a refusal such as `FORBIDDEN`?); the team A issue's `inverseRelations` (is the team B blocker left out, returned with no issue, or is the nested read refused?). Then cancel the four issues and move them to the trash.

### Item 9: how a team is added to an installed app (plan Task 2)

- **How established:** `unverified`. Not run in this build.
- **Answer so far:** none beyond the README's install step through the consent URL.
- **Still to run:** with a live workspace, a workspace admin, the app from item 8, and the go-ahead: repeat the install with team B selected and team A not selected, and read which teams the token then reaches (does a second install add or replace?); read whether the token reaches a public team it was never given; look for any Linear page that lists the teams an installed app can read.

### Item 10: what moving an issue to another team does (plan Task 3)

- **How established:** documentation only, as the spec records it (Linear's "Move an issue to another team", read 2026-12-08). Not run in this build.
- **Answer so far:** a new identifier on the destination team, the old one still resolving; team labels removed; the project removed unless the project already has the destination team; relations kept; the status mapped to the closest. Whether the parent link survives is not stated, so the placement steps in `references/cross-repo.md` always confirm the parent.
- **Still to run:** with a live workspace with two teams and the go-ahead: on team A a scratch parent, a sub-issue of it whose description carries `Lands in: https://github.com/acme/console (awaiting placement)`, and a third issue that blocks the sub-issue. Move the sub-issue to team B in the Linear app, read it back by its old and new identifiers, and record whether the parent link survived, what the `blocks` relation shows from each end, and the documented effects as a cross-check. Then cancel the three issues and move them to the trash.

### Item 1, remaining part: a private team (plan Task 4, step 1)

- **How established:** `unverified`. Not run in this build.
- **Still to run:** with a private team, an account that belongs to it, and the go-ahead for live writes: check that Linear accepts a `blocks` relation between an issue on a public team and one on the private team, and a sub-issue on the private team under a parent on the public one, through the MCP tools and through GraphQL. Both fallbacks stay as written either way.

### Item 7, remaining part: a private team the account is not in (plan Task 4, step 2)

- **How established:** `unverified`. Not run in this build.
- **Still to run:** with a private team the session's account does not belong to, and the go-ahead for live reads: read what Linear returns for that team's id and a project id on it, and whether a parent's sub-issue list read with that account includes a sub-issue on that team.

### Item 2 and decision 7's last bullets: the status Action on a live repository (plan Task 4, step 3)

- **How established:** code read (the spec's item 2) and stub tests (`tests/test_status_action_run.py`, added in this build). Not run live.
- **Still to run:** two scratch GitHub repositories with the status Action installed, a live workspace, and the go-ahead. Run the lead's Action with a to-spec parent whose sub-issues sit in another project and on another granted team, at a same-named path status, at a completed state, at a listed `Also merged on this team` status, and at a status that is not recognized. Then run a member's Action where the lead's parent sits in one of the member's own projects on one team, once with the same path and once with a different one.

### Items 3 and 5: a large project (plan Task 4, step 4)

- **How established:** `unverified` for a large project. The spec's item 3 measured a draft of the relations recipe, and its item 5 the description filter, on a workspace of about 240 issues.
- **Still to run:** with read access to a project of thousands of issues and the go-ahead for live reads with a personal API key: run the `### Relations and ties` recipe and the `Lands in:` description filter of `references/graphql.md` against it, and record the reported complexity, the reply size with descriptions reduced, the time, and the pages read.

### Item 4 and decision 7's branch rule: PR links Linear makes on its own (plan Task 4, step 5)

- **How established:** `unverified`. Not run in this build.
- **Still to run:** with a scratch GitHub repository with the Linear integration, a scratch issue, and the go-ahead: check whether Linear attaches a PR whose title or body mentions an identifier with no magic or relation word, and whether renaming a branch whose name carried an identifier takes back the link Linear made from it, before a PR opens and after.

### Item 6: Codex and a home repository's instruction files (plan Task 4, step 6)

- **How established:** `unverified` for Codex. Not run in this build.
- **Still to run:** with a Codex session in a scratch home repository (no Linear access needed): record which of `AGENTS.md`, `CLAUDE.md`, and an `@` import Codex loads from the root and from a subdirectory.

### A status Action script from an earlier release (plan Task 4, step 7)

- **How established:** not run. This build skipped Tasks 1 to 4 as instructed, though this step needs nothing live.
- **Still to run:** write the script as first released (commit `69ec8e5`, `git show 69ec8e5:templates/status_action.py`) to a scratch directory outside the repository, and run `CrossRepositoryParentTests` from `tests/test_status_action_run.py` against it with that directory first on `sys.path`.

## Field names in the GraphQL recipes

- **How established:** `unverified` in this build. The plan's check is an introspection of Linear's public schema; this build sent no request to Linear. The new selections are `relations { nodes { type relatedIssue { ... } } }`, `inverseRelations { nodes { type issue { ... } } }`, `team { key }`, `project { name }`, `labels { nodes { name } }` on a child, and the filter `description: { containsIgnoreCase: "Lands in: " }`. The spec's items 1, 3, and 5 sent requests that used `relations`, `inverseRelations`, and `containsIgnoreCase` against a live workspace on 2026-12-05.
- **Still to run:** introspect Linear's public schema (or read one live reply) for each selection above, and record the date here.
