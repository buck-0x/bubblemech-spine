# Promotion path and the status Action

Date: 2026-10-27
Status: Approved 2026-11-02 (revised after review on 2026-10-28, after research on 2026-11-02, and after a second review on 2026-11-02); superseded in part by `docs/specs/2026-11-28-target-repo-and-folder-projects-design.md` (section 5's one contract supplying the project: the Action also reads the folder files in its checkout and lists every project of this repository; "to-spec parents and release-scope issues awaiting Ready for Dev in the configured project": in this repository's projects, with this repository's to-spec parents also found by permalink across the team; the Deviations entry "Approved parents are followed only in the configured project, like to-spec parents": approved parents are followed in this repository's projects, narrowed by the shared line, and this repository's to-spec parents wherever they sit)

## Problem

Three gaps share one cause: the plugin models exactly one Git event, a merge that Linear turns into Done, and leaves everything after it to people.

1. **A merge Linear does not act on strands the issue.** With the GitHub integration installed, the lifecycle forbids setting In Review or Done by hand, and the only exception is a to-spec parent. When a merge does not close an issue (the PR targeted a branch whose rule says "no action", the PR used a non-closing word or none, the magic word sat in a PR comment, another linked PR is still open, the repository is not covered by the integration, or the issue's team has different rules), the issue stays in In Review and nothing in the plugin notices or repairs it. A stuck issue also keeps blocking the work that depends on it.
2. **Granular "done" does not fit.** Many repositories move a change through more than one state after review: merged to `staging`, merged to `main`, released. Their teams map Linear branch rules to statuses such as In Staging and treat Released as Done. The plugin has no place for those statuses. Worse, Linear's GitHub integration never moves an issue on a promotion (a `staging` into `main` PR), because promotion PRs do not inherit the links of the PRs they carry, so the later statuses are set by hand or not at all. Linear Releases can move issues on a promotion, but with limits that keep it from closing this gap ("Linear's native options" below).
3. **Anything the plugin does today needs a session.** Skills run only when a person starts an agent. Promotions, releases, and missed merges happen when no agent is running, so any repair that lives only in skills still depends on someone remembering to start one.

## Intent

Correct issue statuses must not depend on a person remembering to do anything after one-time setup (decided by your human partner). Each repository declares the ordered steps its changes pass through after review; a GitHub Action in the repository keeps every issue's status at the furthest step its change has provably reached, on every merge, push, and release, with a scheduled run as a safety net. Git and release records are the evidence. Linear's own automation stays the fast path where it works; sessions keep a fast path of their own; neither is required for correctness.

The intent covers every status that follows from a merge, a promotion, or a release record. Statuses before a merge (In Progress, In Review) describe work in flight: Linear's open and review rules set them with the GitHub integration, and sessions set them without it, as today.

## Goals, non-goals, anti-goals

Goals:

- After one-time setup, every status that follows from a merge, a promotion, or a release record is set without a person: on the triggering event, or by the next scheduled run at worst (GitHub may delay a schedule; see platform facts).
- One ordered **promotion path** per repository, declared in the tracker contract, mapping each step to one of this team's statuses.
- A one-row default (`<default branch>` to Done) that reproduces today's statuses exactly.
- Repair when Linear misses a transition it should have made, and catch-up for promotions Linear cannot see.
- Forward-only, evidence-bound status writes that never override a person.
- Repositories that share one Linear team can follow different paths.
- Release scope (`scope:release`, the evidence ladder for deployment and acceptance) kept separate; only its mechanically evidenced first stage is automated.
- Reported rather than applied where team settings are concerned.

Non-goals: per-issue paths; branch patterns or per-version release branches (`release/*`) as steps; tracking cherry-picks or backports across branches; detecting reverts (revert PRs are never evidence, but the reverted change's evidence stands); Linear Releases as a release record or a driver (its automations stay outside the path, under the existing manual check that section 10 extends); Loops or any other Linear AI feature as a driver ("Linear's native options"); a GitHub credential that reads another repository (repositories share an issue's progress through Linear instead; section 3); automating acceptance or any other human decision; replacing Linear Releases; a hosted GitHub App or service (revisit if the plugin must react to changes made in Linear, or if keeping a workflow in each repository becomes a burden).

Anti-goals (failures even if everything else works):

- A status that follows from a merge, a promotion, or a release record is correct only if someone starts a session or runs a command.
- The plugin moves an issue backward. (Linear's open and review rules may still move an issue back when a new PR links it, which no doc confirms either way; section 4 treats such a move as a hold that the PR's merge ends.)
- Released, or any release-record step, is inferred from a merge, by the plugin or by a team setting that validation passes.
- A status a person set is overwritten.
- A magic word a person adds to a promotion PR leaves an issue behind its evidence once the promotion merges (scenario 13 tests that it does not).
- An issue gets a second completion comment.

## Constraints

- `main` is always GitHub's default branch; the entry branch may be a different branch (decided by your human partner).
- Several repositories share one Linear team and need different paths (decided by your human partner).
- Linear's PR automation is a team setting keyed by target branch and shared by every repository whose PRs link that team's issues, including repositories that do not use this plugin and that validation cannot see.
- Agents write to Linear through the person's own account, so issue history cannot tell an agent's change from that person's.
- Path branches are long-lived and never rewritten.
- Skills never change team or repository settings; they report the exact change for a human.
- Claude Code and Codex ship the same skill set.

## Platform facts verified

From [Linear's GitHub integration docs](https://linear.app/docs/github) (read 2026-10-27), in addition to the facts recorded in `2026-10-22-completion-scopes-design.md`:

- Default automation moves linked issues to In Progress when a PR opens and Done when it merges. Branch rules are keyed to the **target** branch only, accept regex, and may override a default event with "no action". The docs' own example maps a merge into `main` to a status named Deployed. The settings-validation reference's effective-rule algorithm (a rule with `targetBranch: null` applies to every target without a specific rule) is the schema-backed reading of the default.
- Promotion: when several merged PRs' branch is merged into another branch, Linear "will not auto-detect any Linear issues that were linked in the previous PRs"; each issue must be linked anew in the new PR's title or description.
- Commit magic words move an issue to In Progress when the commit is pushed and to Done "when the commit reaches the default branch". The docs do not say whether branch rules apply to commits.
- A branch name containing an issue ID links the PR; `skip` or `ignore` with the ID in the PR description suppresses that. Magic words in PR comments do not link.
- Branch rules, like all PR automation, are team settings shared by every repository whose PRs link that team's issues.

Rechecked on 2026-10-30 against the same docs and Linear's changelog ([research note](../research/2026-10-30-linear-ai-tools.md)):

- The closing words now include the `complete*` and `implement*` forms and `linear issue` (changelog, 2026-04-02 and 2026-07-02).
- Magic words in a revert PR's description are honored (changelog, 2026-04-09), so Linear itself may act on a revert PR.

From [Linear's GraphQL schema at commit 8397645](https://github.com/linear/linear/blob/8397645bc0a496f68896b18ec6453dddd5e51927/packages/sdk/src/schema.graphql) (dated 2026-10-28, read 2026-10-30):

- `IssueHistory` records each change's `createdAt`, `fromState`, and `toState`. Its `actorId` is null for a change made by an integration, an automation, or the system, and its `botActor` names the bot; the field's description gives `github`, `workflow`, and `ai` as examples of its `type`.
- Git automation states and target branches each belong to a team and have no repository field.
- `Team.loops` and `Organization.loops` list a team's and the workspace's loops. No field documented in the schema reads release automations.

From [Linear's OAuth 2.0 docs](https://linear.app/developers/oauth-2-0-authentication) (read 2026-10-28):

- Since April 1, 2026, OAuth access tokens are valid for 24 hours and refresh tokens rotate, so a token stored once in a CI secret stops working within a day.
- The client credentials grant (`grant_type=client_credentials`, enabled per app) issues an `app` actor token valid for 30 days with no refresh token. The docs direct CI to request a new token at the start of each run and to request again on a 401.
- Such a token reaches only the teams granted to the app. The OAuth page still says it reaches all public teams, but [Linear's changelog of 2026-10-22](https://linear.app/changelog/2026-10-22-slack-and-github-loops) (read 2026-10-30) records a fix limiting client-credentials tokens to the app's selected teams. The newer source wins: an admin grants the configured team through the app's team access, whether the team is public or private.
- An app holds at most 1,000 active client-credentials tokens, all with the same scopes. Requesting different scopes revokes every existing `app` token; an `app` token from another grant type prevents parallel tokens; rotating the client secret invalidates them.
- `issues:create` allows creating and updating issues; `read` is always present.
- The revocation endpoint (`/oauth/revoke`) is documented for user access. The docs do not say whether it revokes a client-credentials token.

From [Linear's OAuth actor authorization docs](https://linear.app/developers/oauth-actor-authorization) (read 2026-10-27): an `app` actor's mutations, status changes included, appear as the app rather than a user.

From the GitHub Actions docs (read 2026-10-28):

- Scheduled workflows run only from the default branch, can be delayed under load, and in public repositories are disabled after 60 days without repository activity. `workflow_run` likewise fires only for a workflow file on the default branch.
- Events created with a workflow's `GITHUB_TOKEN` (a tag, a release, a push) start no new workflow run, except `workflow_dispatch` and `repository_dispatch`.
- A concurrency group keeps at most one pending run by default (`queue: single`): a newer pending run cancels the older one. `queue: max` allows up to 100 pending.
- Organization secrets are not available to private repositories on GitHub Free, and repositories owned by a personal account have none. Anyone with write access to a repository can read its secrets through a workflow.

Not exercised against a live team. Not confirmed in any doc: Linear's open or review rules moving an issue back from a later `started` state (section 4 no longer depends on it either way); whether a change by the GitHub integration carries a `botActor` of type `github` in practice (the schema documents the field, not what each integration writes); the completed-category effects in section 1.

## Linear's native options

Linear's AI and other native features were checked against this design on 2026-10-30; the [research note](../research/2026-10-30-linear-ai-tools.md) has the sources. None of them can drive the path.

- **Linear Releases** (Business and Enterprise; not AI). With one pipeline per repository and environment, each synced from that repository's CI by Linear's release CLI, release automations filtered by pipeline can move issues per repository on promotion and on release, even on a shared team. Linear's docs recommend a pattern close to this design's: a started "Merged" status set on merge, then a release automation. It is not the driver because:
  - the CLI finds promoted issues through commit titles, so it sees merge-commit and rebase promotions but not squash-merged ones, which section 3's carrier chain follows;
  - Linear documents no forward-only rule, no treatment of a status a person set, and no behavior for completed or canceled issues;
  - Business allows 15 pipelines, about five repositories with three steps each, and every pipeline needs its own CI access key;
  - it has no counterpart for repairing a merge Linear missed, moving a to-spec parent, or recording Ready for Dev.

  A repository that already uses Releases keeps its automations outside the path (section 8), and validation reports any that land in a path status (section 10). A `Linear release pipeline <name>` release-record source could be added later for a repository whose promotions are never squash-merged; it is left out until one needs it.
- **Loops** (background Linear Agent runs on all plans, billed in AI credits) are the only AI feature that can change a status without a person. Their GitHub triggers are pull-request events only: nothing fires on a push, a tag, a GitHub Release, or a deployment, and the docs show no target-branch filter. Each run is an LLM decision with no forward-only or evidence guarantee. Loops pause when the workspace's credits or a spend limit run out, which would make correct statuses depend on an admin topping up, against the intent.
- **The rest** acts only when a person prompts it, never sets a status, or receives no Git events: Linear Agent chat and skills, Triage Intelligence, coding sessions, Code Intelligence, the MCP server, and the agent platform. An agent app hosted for Linear would still need its own GitHub App to see pushes, tags, and releases, which is the hosted service the non-goals defer.

## Design

### 1. The promotion path

The contract gains a `## Promotion path` section:

| Step | Reached when | This team's status |
|---|---|---|
| `staging` | the change has reached `staging` | In Staging |
| `main` | the change has reached `main` | In Main |
| release | a release record contains the change | Done |

- Release record: `tags matching v* except *-*` (one of: `tags matching <pattern>`, optionally followed by `except <pattern>`; `GitHub Releases`; `deploy workflow <name> to <environment>`; required when a release row exists). Tag patterns are globs over the whole tag name, so `v*` alone also matches a prerelease tag such as `v1.3.0-rc.1`.
- Status driver: `action` (section 2)
- Also merged on this team: none (optional; see "Merged and closed" below)

Rules:

- Rows are in promotion order. Branch rows name exact branches. There is at least one branch row, and it comes first. At most one release row, and it comes last.
- The first row is the **entry step**: the branch feature PRs target.
- The last row's status is a completed-category state. Every earlier row's status is an active state in the `started` category, distinct from every other row, from Todo, In Progress, In Review, and Needs Human, and from every mapped release stage. Linear treats completed as finished: completion time, cycle and project progress, no cycle rollover, auto-archive, parent auto-close (observed behavior; Linear's status docs do not list these effects). A status an issue passes through before its own last step therefore never sits in completed.
- The path's last status and the release ladder's Done may be different completed states: implementation work can end at Released while a release-scope feature ends at Accepted. A release-scope feature that is released and then awaits acceptance waits in a `started` stage (Production Acceptance), never in the path's completed Released. Existing text that says "Done" means the path's last status for implementation work and the ladder's Done for release-scope work; section 11 lists where that is spelled out.
- A contract without the section has one row: the repository's default branch, resolved from the remote (never assumed to be `main`), with the contract's Done, and the `linear` driver. Setup writes that row explicitly for simple repositories.

#### Merged and closed

Two terms replace the single "merged and closed" moment. Neither is a status name; the example's `main` status is In Main to keep them apart.

- **Merged**: the issue has reached the entry step. Its implementation work is finished.
- **Closed**: the issue has reached the last step, or was canceled.

In a one-row path the two coincide. Where a rule reads merged from Linear rather than from Git (a blocker check, a dependency check), an issue is merged when its status is a completed state, a non-final status on this path, or a status listed under "Also merged on this team". That list names the non-final path statuses of other repositories on a shared team, so a blocker at another repository's In Staging still clears; setup fills it with your human partner. A status the contract does not recognize counts as not merged and is reported.

Each existing rule keys to one of them:

| Rule | Keys to |
|---|---|
| Finish boundary, completion comment, acceptance-criteria ticks | merged |
| A blocker clears for the work it blocks | merged, or canceled |
| Release-scope Ready for Dev ("every implementation issue it depends on is closed") | merged, or canceled |
| Retirement of a plan's parent or a to-spec parent | the parent merged; each child merged or canceled |
| The path's last status (Done in a one-row path) | closed |

#### Entry branch and the default branch

`main` is always GitHub's default branch in the repositories this serves, while feature PRs may target another branch such as `staging`. Work integrates on the entry branch, so every plugin rule that names the default branch because work starts or lands there means the entry branch instead:

| Rule | Today | With a promotion path |
|---|---|---|
| to-spec landing (template, "Publishing specs (to-spec)", step 3) | the spec commit lands on the default branch; ticket branches start there | lands on the entry branch; ticket branches start there; the landing commit is read from `<remote>/<entry branch>` |
| Repo links (fundamentals "Source-of-truth principle", the template's link bullets, lifecycle "Finish once") | current content links to the default-branch path; branch links are rewritten to it at completion | the entry-branch path; permalinks pin a SHA reachable from a path branch |
| Retirement (template, "Retiring specs and plans") | retire on the default branch, or merge the retiring branch without squashing | the same, on the entry branch |
| Spine (fundamentals "Project spine" and "Spine merge gate", `setup-spine`, `amend-spine`, `orient-spine`, `migrate-linear-tracking`'s gate check, `templates/spine-section.linear.md`, the spine link recipe in `references/graphql.md`, the README's gate paragraph) | the default branch is the canonical allocation source, the target of spine PRs, and where the merge gate is installed | the entry branch for all three; branch protection, the required `validate-spine` check, and the queue or strict-checks rule apply to the entry branch. `validate-spine` rejects a PR that changes spine files together with any other path, which a promotion carrying an amendment always does, and in queue mode a promotion carrying two amendments fails too. So `templates/spine-merge-queue.yml` and `templates/validate-spine.py` read the entry branch from the contract at run time (the first path row; without the section, the default branch from the event payload) and pass a PR or queue group whose base is any other branch without validating it. The file stays identical in every repository, so `setup-spine` keeps copying it unchanged and migration's comparison with the template still holds; existing repositories receive the new template once through that comparison. Migration adds the gate's required check and queue or strict-checks rule on the entry branch. |

Rules that mean GitHub's default branch keep it. Linear's commit-message linking (a closing word sets Done when its commit reaches the default branch) is a property of GitHub's default, which is why validation checks it on multi-row paths.

Agents and the Action read the entry branch from the contract's first path row. A contract without the section has a one-row path whose entry branch is the remote's default, resolved as `amend-spine` does today (`git ls-remote --symref <remote> HEAD`).

Path branches are long-lived and never rewritten, because permalinks, ledger rows, and step evidence depend on their history. A hotfix merged straight into `main` is back-merged into `staging` by the team's own process; the plugin neither does nor requires that, and the hotfix's evidenced step is still `main`.

### 2. Linking and the status driver

- Feature PRs keep `Fixes <ID>` and `Part of <parent-ID>`. A merge into the entry branch moves the issue to the entry status, through the team's merge rule or the Action, depending on the driver below.
- A stacked PR that merges into a feature branch keeps its words; its change becomes evidence once it reaches the entry branch (section 3).
- A PR that targets a later path branch directly (a hotfix into `main`) uses the same words; it enters the path at that branch's step.
- **Promotion PRs** (one path branch into the next) carry no magic words for the issues they promote, and their head branch carries no identifier. A closing word there would apply that PR's open and review rules, which may pull promoted issues back to In Progress or In Review (unconfirmed; platform facts). Promotion is reconciled from Git (sections 3 to 5), never through PR links.
- Release-scope issues are not on the path. Their linking and stage rules are unchanged.
- In a multi-row path, magic words belong in PR titles and descriptions only, never in commit messages. A closing word in a commit message can set Done when the commit reaches the default branch and skip intermediate steps; this includes squash commits whose message GitHub builds from the PR description. Validation reports the exposure (section 10).

#### Status driver

Linear's branch rules are team settings, so two repositories on one team cannot map the same branch to different statuses through them: `main` cannot mean In Main for one repository and Done for another. The contract names who sets the status when a change merges into a path branch:

- **`linear`** (the default for a one-row path): the team's branch rules set merge statuses and must match this repository's path. The Action repairs what Linear misses and reconciles promotions and releases.
- **`action`** (the default for a multi-row path): the team's merge rule for every branch on this repository's path is "no action", and the Action sets the merge status from this repository's contract, then reconciles promotions and releases as under `linear`.

Draft, open, and review events stay with Linear under either driver, because they mean the same thing in every repository (In Progress, In Review). Without the integration, sessions set those pre-merge statuses as today. With the Action installed, the merge status and every later one belong to the Action whatever the integration setting; without the integration a session that sees its PR merge sets only the entry status, as section 6's fast path, never a later path status. Existing text that tells a session without the integration to set every state itself, or to set Done at completion, is qualified to say so (section 11).

A multi-row path defaults to `action` because it needs the Action for promotions anyway, and one writer for every merge status leaves the team's rules for path branches at "no action", which cannot conflict with another repository's path. `linear` stays available for a multi-row path whose team rules already match it. Either way the team's rules apply to every repository on the team, including repositories that do not use this plugin: under `action` their merges into a path branch stop moving issues, and under `linear` they land in this path's statuses. Setup says so before your human partner changes a rule. Every repository on the team that merges into a branch whose rule reads "no action" needs `action` as well. Separate Linear teams per repository avoid the question entirely and remain the simpler choice where they fit.

### 3. Evidence for a step

An issue's **evidence PRs** are merged PRs in this repository, into any base, that link it with full automation: a closing word with its identifier in the PR title or description, or its identifier as a whole segment of the PR's head branch name. Two kinds never count: a PR whose description says `skip` or `ignore` with the identifier, and a revert PR (GitHub's `revert-<number>-<branch>` head branch or a `Revert "` title). Linear now honors magic words in a revert PR's description and may move the issue itself; the Action still never counts the revert, and section 4's holds and ahead-of-evidence report cover whatever Linear does. Non-closing words (`Part of`, `Contributes to`), relation words, and magic words in PR comments never make a PR evidence for that issue: they say the PR contributes rather than completes, and counting them would move a parent forward with its first sub-issue. The closing-word list is Linear's, pinned from its current docs page when the script is built; the list grew twice in 2026 (platform facts), so a release that touches the script rechecks it. Find evidence PRs through Linear's PR attachments when present, and otherwise through the PR lists GitHub returns for this repository (section 5 collects them once per run; no per-issue search). The rule is the same with the integration off; only the source changes. A PR's **merge commit** is its `merge_commit_sha` (for a rebase merge, the last rebased commit), read from GitHub, never inferred from the Linear status. Without GitHub access, reconciliation reports `path evidence unavailable: <ID>` and writes nothing.

- **Branch steps and the carrier:** each evidence PR has a **carrier commit**, starting with its merge commit. A path branch is reached when the carrier is an ancestor of that branch's tip after a fetch (`git merge-base --is-ancestor <carrier> <remote>/<branch>`), and the carrier stays the same. Otherwise it is reached when the carrier is an ancestor of the head commit of a PR merged into that branch (a squash or rebase merge of a promotion, or of a feature branch into the entry branch); the earliest such PR by merge time wins, and its merge commit is the carrier from then on. The chain carries evidence through any number of squash-merged hops, from a stacked PR's feature branch into the entry branch, and into the release step. Each evidence PR keeps its own chain. Promotions are PRs, or direct pushes that keep history (a fast-forward or a merge commit); a squashed direct push has no PR to follow, so it breaks the chain and is unsupported.
- **Off the path:** an evidence PR whose chain has reached no path step (merged into a feature or integration branch that never reached the entry branch, or that was abandoned) is reported with its age as `path evidence off-path: <ID> (PR #<number> into <branch>)`. Under the several-PRs rule below it keeps the issue from advancing, so the report is what keeps that from happening in silence.
- **Entering later:** a PR whose change first reaches a later path branch (a hotfix into `main`) counts as having reached every earlier step.
- **Release step:** reached when the configured release record contains the last branch step's carrier: a tag matching the pattern (`git tag --contains`); the tag of a published GitHub Release that is neither a draft nor a prerelease; or a deployment to the named environment whose `sha` has the carrier as an ancestor, with a `success` status from a run of the named workflow. GitHub's deployment object names no workflow, so the Action reaches the run through the deployment status's log URL, or matches the workflow's successful runs by commit; the lookup is left to the builder.
- **Several PRs:** an issue reaches a step only when every evidence PR has reached it and no closing-linked PR remains open, whatever its base. Closed, unmerged PRs are ignored. An open PR that holds an issue back is reported with its age, so a stale one does not block in silence. This mirrors Linear's rule that status follows the final linked PR.
- **Spanning repositories:** an issue spans repositories when Linear's PR attachments show linked PRs in more than one repository. Under the `action` driver no team rule closes it when its last PR merges, as Linear does today, so the Actions must. An Action cannot read another repository's Git history with its own token, so the involved repositories share progress through Linear:
  - Each involved repository's Action keeps a **path record** on the issue: an attachment keyed by a URL unique to that repository's status workflow, so rewriting it replaces it. The record holds the repository's evidenced step and its status and whether that part has reached its own last step, or `no part` when the repository's PRs only contribute.
  - An Action advances a spanning issue only when every linked PR in every repository has merged or closed, every other repository has a record written after its last linked PR merged, and every other record shows `no part`, a part at its last step, or this repository's own evidenced status. It then sets its evidenced status under section 4's rule and guards.
  - Parts at different non-final statuses hold the issue at its current status, reported as `spans repositories: paths disagree: <ID>`. A repository with no current record (no Action installed, or none run since its PR merged) holds it too, reported as `spans repositories: <ID> (no record from <repository>)`.
  - When every part has reached its last step and the last statuses differ, only the Action of the repository whose name sorts first writes, so exactly one completed status is set.
  - Without the GitHub integration Linear lists no PRs, so an Action sees another repository's part only through that repository's path record.
- The issue's **evidenced step** is the highest step reached. Its status is expected to be that step's status.

### 4. The reconciliation rule

One rule, the same wherever it runs: when an implementation-scope issue's evidenced step is ahead of its status, set the evidenced step's status.

Guards:

- Forward only: never set a status earlier on the path than the current one, and never past the evidence.
- Only from a backlog, triage, or unstarted state, In Progress, In Review, or an earlier path status. Any other status (Needs Human, another `started` state, a release stage) is reported, not changed.
- Only issues on the configured team.
- **Holds:** an issue is held when the most recent status change made after its latest evidence PR merged moved it backward: to a status earlier in the order than the one it left. The order is backlog, triage, and unstarted states; In Progress; In Review; then the path's statuses. Direction alone decides, so a person's Todo to In Progress after the merge is forward and never holds. A move from a state outside the order (Needs Human, completed, canceled) into the order holds when it lands below the issue's evidenced step as computed now. Reconciliation preserves a hold and reports `path held: <ID> (moved back to <status>)`. Only changes after the latest evidence merge count, so a hold ends when anyone moves the issue forward or another closing-linked PR merges. Any forward move ends it, including one Linear's review rule makes when a later contributing PR opens; a person who needs the issue kept back through such events uses Needs Human, which the Action never changes. The second case covers a follow-up or hotfix PR whose opening made Linear move the issue back: while that PR is open the issue is not advanced (section 3), and once it merges the earlier move no longer counts. Forward changes never hold, so the plugin's own writes cannot, and nothing has to tell an agent apart from the person whose Linear account it uses. This read uses the issue's history; when the history is unreadable, reconciliation writes nothing for that issue and reports it.
- Never touch release-scope, completed, or canceled issues (the release-scope exception is section 5's Ready for Dev).
- No assignment change. Like a release-stage advance, recording a Git fact is not taking over the issue.
- A status ahead of its evidence is reported (`path ahead of evidence: <ID>`), never moved back.
- Every write follows a fresh read and is read back afterward. Linear has no compare-and-set, so a person's change in the seconds between the read and the write can still be overwritten by a forward, evidenced move; the read-back reports it, and the next run reports any remaining mismatch.

### 5. The status Action

The Action is the core of this design: it is what makes statuses correct without a person. It is recommended for every repository, simple ones included, required for a multi-row path, and setup proposes it by default (decided by your human partner).

**Triggers.**

| Event | Why it runs |
|---|---|
| Push to a path branch | A merge or a promotion into that branch. A merge is a push to its base, so no `pull_request` trigger is needed and no PR code ever runs with the secret. |
| Tag push, release published, or `workflow_run` of the named release or deploy workflow, per the release record | The release step. A tag, release, or push created with another workflow's `GITHUB_TOKEN` starts no run, so setup names the workflow that creates tags or releases and `workflow_run` follows it. |
| Schedule (every 6 hours by default) | Safety net: missed events, failed runs, Linear outages |
| Manual run | Same as the schedule; a dry-run input lists what it would change and writes nothing, and a lookback input widens the first run after install |

Every run is a full sweep; the event decides only when it runs, never what it covers. Runs are serialized per repository in a concurrency group that never cancels a run in progress; when GitHub replaces a pending run with a newer one, nothing is lost, because the newer run covers the same issues. The workflow's branch and tag filters are rendered from the contract at install, and validation reports drift between them.

**What it does on each run.**

1. Checks out the entry branch's tip and runs the script and contract from there, whatever started the run, so every trigger reads one contract: path, release record, driver, also-merged statuses, team, project. The workflow file must also be on the default branch, because GitHub runs schedules and `workflow_run` only from there.
2. Collects the issues in scope:
   - identifiers linked by this repository's PRs merged into any base within the lookback window: 30 days by default, extended back to when the oldest issue in the next bullet first entered a path status (from its history), so an old issue's evidence is always in the listing;
   - issues on the configured team at a non-final path status;
   - issues carrying this repository's path record that are not completed or canceled;
   - to-spec parents and release-scope issues awaiting Ready for Dev in the configured project.

   An issue at a non-final path status with no PR in this repository belongs to another repository on the team and is left to that repository's Action; it is not reported as evidence unavailable, which means only that GitHub could not be read.
3. Computes each issue's evidenced step (section 3) and applies the rule and guards (section 4).
4. Makes the other updates that follow mechanically from Git and Linear facts:
   - **Path records:** writes or replaces this repository's path record on each spanning issue in scope (section 3), after a fresh read, whether or not the issue's status changes.
   - **To-spec parent:** moved to the entry status when every sub-issue has merged or been canceled, at least one has merged, and no PR remains to move it; a parent that has its own evidence PR is capped by its sub-issues instead (section 9). A parent whose sub-issues were all canceled is reported for your human partner, as the template asks today.
   - **Release-scope Ready for Dev:** written only when the issue already has a `## Release evidence` block, Ready for Dev is mapped, the issue is not yet at a mapped stage, and every implementation issue it depends on has merged or been canceled (read from Linear as section 1 defines). The Action re-reads the block immediately before writing, ticks the Ready for Dev line citing the dependencies' PRs, then sets the mapped status. Anything else (no block, Ready for Dev unmapped, a stage already set, a dependency at a status the contract does not recognize) is reported, never written, because an Action cannot ask.
5. Writes a job summary listing every change, its evidence, and the cause when it repaired a merge Linear missed, plus every report. It names issues by identifier and status only, never by title or person, because job summaries in public repositories are public.

A run fails when it could not evaluate an issue (evidence unavailable, history unreadable, Linear or GitHub unavailable), so the gap shows in the Actions tab and in validation. Holds, statuses ahead of evidence, issues spanning repositories, stale open PRs, and evidence off the path are informational: they appear in the summary and in orientation.

The Action writes statuses, path records, and the Ready for Dev line, nothing else. Deployment and acceptance stages beyond Ready for Dev, Needs Human, comments, and assignments are never written by it.

**Identity and access.**

- **Linear:** the Action authenticates as a Linear OAuth app through the client credentials grant. It stores the app's client ID and secret, requests an `app` actor token at the start of each run with a fixed scope set (`read,issues:create`), and requests again on a 401. Its writes appear as the app. The app serves nothing else, because a request with different scopes would revoke every token it holds. An admin grants the app the configured team, public or private (platform facts). Each run confirms the token can read that team before evaluating any issue; a run that cannot fails as one without a token does.
- **Token budget:** an app holds at most 1,000 active tokens, each valid for 30 days. The Action revokes its token at the end of each run if Linear allows it (open below). If it does not, every run's token counts against the cap for 30 days: about 120 scheduled runs plus event runs per repository each month, so one app serves a handful of repositories, and setup tracks how many repositories share an app and proposes another before the estimate passes the cap.
- **Secret storage:** the client secret goes in the most restricted store the repository's plan offers: an environment secret whose deployment policy allows only the path branches, the default branch, and release tags; otherwise an organization secret shared to selected repositories; otherwise a repository secret. Anyone with write access to the repository can read it through a workflow, so the secret's reach is the team access granted to the app, and CODEOWNERS covers the workflow and the script.
- **GitHub:** the workflow's token is read-only (contents, pull requests, deployments, actions) and reads this repository only. Checkout uses `persist-credentials: false`, so the script passes the token explicitly to the fetches it makes, including `refs/pull/<number>/head` for a squash-merged PR whose branch was deleted. Third-party actions are pinned by commit SHA.

**Failure.** A run that cannot finish (Linear or GitHub unavailable, an unreadable contract, no token) fails visibly in the Actions tab after writing whatever it had already confirmed; the next run picks up the rest.

**Install and code.** The workflow and a single script are copied into the repository, as `validate-spine` is today; the script is Python using only the standard library, and it holds the whole reconciliation rule so it could later run inside a hosted App unchanged. Installing it creates nothing in Linear; the OAuth app, its team access, and the secret are one-time steps a person takes, which setup walks them through.

**Optional link check (phase 2).** An opt-in job, off by default, fails a PR into the entry branch that links no issue (no closing word in the title or description and no identifier in the head branch). It runs on the PR event with no secret, since it reads only the PR's own metadata. It is enforcement, not automation: a change linked to no issue cannot move any issue.

**Why deterministic tooling here.** The escalation criteria in `references/fundamentals.md` reserve deterministic tooling for failures that persist with the skill loaded. Promotions, releases, and merges by people happen when no skill is loaded at all, and the goal is that correctness never waits for one, so instructions alone cannot meet it. Handing the job to a Linear loop would replace the session with an LLM run on prepaid credits, which keeps neither the determinism nor the independence from people ("Linear's native options").

### 6. Sessions

Sessions follow the same rule and guards and never fight the Action, since both only move issues forward to the same evidenced step.

- **Finish:** when a session sees its PR merge, it re-reads the issue once. If the expected status is missing, it applies it and adds one line to its existing completion summary: `Status repaired to <status>: <cause>`. This is a fast path; the Action would make the same change.
- **Before a decision:** blocker checks at start, resume, finishing a dependent, and release Ready for Dev reconcile each issue they base a decision on, so a stuck blocker never blocks while waiting for the next scheduled run.
- **Orientation** (`orient-spine`) writes nothing. It lists issues at non-final path statuses under "Awaiting promotion", grouped by step, separate from in-flight work and outside the claim check (their branches are gone after merge by design), with the `path behind`, `path ahead`, `path held`, `path evidence off-path`, and `spans repositories` warnings, and `status Action not installed` or `status Action failing` when either applies.

Without the Action, a one-row repository keeps today's behavior plus these session repairs: best effort, dependent on someone starting a session, and reported as such by validation and orientation. A multi-row path is never configured without the Action (section 10).

### 7. What still needs a person

- **One-time setup:** installing the Action, creating the Linear OAuth app, granting its team access, storing its secret, and changing team settings (branch rules, commit linking, auto-close), which skills report and never change.
- **Human decisions:** acceptance, production authorization, and any Needs Human question. Their statuses follow the release-scope route, set by whoever records the decision.
- **Linking:** a PR that links no issue moves nothing; the optional link check makes that a failing check instead of a silent gap.
- **Issues spanning repositories:** none while every involved repository runs the Action; they share progress through path records (section 3). A person is needed only when an involved repository has no Action, or when its parts sit at different non-final statuses; both are reported.
- **Holds:** an issue someone moved back stays where they put it until they move it forward or a later PR merges.

### 8. Release scope

- Release-scope issues stay off the path. Their stages, evidence block, and route are unchanged, except that the Action records Ready for Dev under the conditions in section 5.
- Path statuses and mapped release-stage statuses are disjoint. The existing rule that no Git automation lands in a mapped stage status stays; the path-automation check (section 10) sits beside it. The Action's Ready for Dev write is not Git automation in that sense: it records the stage's entry evidence first, as the route requires.
- Ready for Dev's entry evidence reads "every implementation issue it depends on has merged (reached the entry step) or was canceled". A deployment record that is also the path's release record may be cited as release-stage deployment evidence when it records the artifact, target, time, and actor the stage requires.
- Fundamentals' "every stage transition, including Done, is set manually after the evidence is recorded" becomes "set by a session, a person, or (for Ready for Dev) the Action after the evidence is recorded, never by Linear's Git automation".
- Linear Releases automations stay outside the path. The existing "Release automations" validation row keeps its manual check and widens it (section 10): a release automation that lands in a path status would be a second writer for the path.

### 9. Parents and retirement

- An implementation-scope to-spec parent moves with its last sub-issue's PR (`Fixes <parent-ID>`) to the entry step and is reconciled like any issue, but its evidenced step never exceeds the lowest step reached by any sub-issue that is not canceled. A sub-issue that has not merged has reached no step, so the parent waits for it: a last sub-issue hotfixed into `main` does not carry the parent past its siblings, and a `Fixes <parent-ID>` PR that merges early (the race the template's "Closing the parent" bullet already warns about) does not move the parent while a sibling is unmerged. That early merge is reported as `parent ahead of sub-issues: <ID>`.
- A to-spec parent found before the entry step with every sub-issue merged or canceled, at least one merged, and no PR left to move it gets the entry status from the Action or a session. This generalizes today's "set Done by hand", which is exactly that rule in a one-row path. When every sub-issue was canceled, your human partner decides, as today.
- The template's "Closing the parent" bullet reads "last unmerged sub-issue" for "last open sub-issue", and "merged" for "closed" and "Done" where it decides whether the parent moves.
- Retirement triggers when the parent has merged and each child has merged or been canceled, not when they are Done. A spec describes implementation, and the plan file belongs to the trunk, not to a release. A canceled parent retires nothing, as today. In a one-row path this is today's trigger.

### 10. Setup, migration, validation

**Setup** asks whether merged changes pass through more than one branch, or count as done only when released.

- No: write the one-row section for the default branch with the `linear` driver, and propose installing the Action, defaulting to yes.
- Yes: read the team's states and branch rules without changing them; propose a path from branch-specific merge rules that land in non-completed states; map each step to a status (reuse with confirmation, create a missing one in `started` only with approval); ask for the release record source and, for tags or releases, the workflow that creates them; default the driver to `action`; list the team's other `started` states and ask which mean merged in another repository (the "Also merged on this team" line). A multi-row path requires the Action, so setup installs it with the path or writes neither.

Either way setup walks your human partner through the OAuth app (client credentials enabled, fixed scopes, the configured team granted explicitly even when it is public) and the most restricted secret store their plan offers, when these do not exist yet. It reports any conflicting team setting for a human to change, naming its effect on the other repositories on the team.

**Migration** proposes the Action for every existing repository, as its own manifest item defaulting to yes. A contract without the path section needs no edit; its one-row default already applies. When the team's branch rules show a branch-specific merge rule into a non-completed state, or your human partner asks, migration proposes the section with the detected path and the Action as one manifest item, together with the template sentences it changes (Status flow, Completion, the blocker rule, Ready for Dev's evidence, the to-spec "Closing the parent" bullet, the retirement trigger), on the completion-scope precedent: a contract never carries a multi-row path without them. A repository with a spine whose entry branch is not the default gets a manifest item adding the merge gate's required check and queue or strict-checks rule on the entry branch, beside the gate-file comparison that proposes the updated workflow and validator. Migration likewise compares the installed `status-action.yml` and `status_action.py` with the plugin's templates, rendered with this contract's filters, and proposes a replacement for each that differs, so a fix to the template reaches installed copies. Migration also proposes the updated Status flow sentence that permits repair, independently of the path. Until then the lifecycle's repair rule qualifies an older contract's "never set them manually", the way its ownership guards already qualify older Needs Human wording.

**Validation** adds rows:

| Check / scope | Expectation |
|---|---|
| Promotion path / local | The section parses; rows are ordered; a branch row comes first; at most one release row, last; a release record is named when a release row exists; "Also merged on this team" parses when present. An absent section is the one-row default. |
| Path states / team | The last row resolves to a completed state; earlier rows to active `started` states; all distinct from each other, from role states, and from mapped release stages. FAIL otherwise. A `started` state that is none of a role state, a release stage, a path status, or an also-merged status: WARN, since blocker checks will read it as not merged. |
| Status driver / local | Reads `linear` or `action`; absent means `linear` on a one-row path and `action` on a multi-row path. |
| Status Action / repository | The workflow and script are installed, match the plugin's templates rendered with this contract (WARN when an older copy is installed, naming migration as the next step), their branch and tag filters match the contract, and the latest scheduled run succeeded within two intervals. Not installed: WARN on a one-row path ("statuses depend on sessions"), FAIL on a multi-row path. Filter drift, a failing run (including one that could not obtain a Linear token or read the configured team), or no recent scheduled run: WARN, noting that GitHub delays schedules and disables them in public repositories after 60 days without activity. Run history unreadable: UNVERIFIED. |
| Path automation / team and path branches | Driver `linear` with integration true: each branch row's effective `merge` rule lands in its status. Driver `action`: each path branch's effective `merge` rule is no action. Either driver: no draft, open, review, or mergeable rule on a path branch lands in a path status. FAIL otherwise. This replaces the single "merge to mapped Done" check, which is the one-row `linear` case of it. |
| Default merge rule / team | One-row path: merge into Done, as today. Multi-row path: the effective merge rule for targets outside the path (the `targetBranch: null` default) is no action; FAIL for any other rule. A merge into any other branch (a stacked PR, `release/*`) would otherwise move an issue to a step its change has not reached, mark it released, or park it in another `started` state (a legacy Merged) that section 4 will not touch. The next step names the effect on every repository on the team. The completion-scope sentence "The default merge-to-Done rule stays" becomes conditional on a one-row path. |
| Commit-message linking / team and repository | Multi-row paths only: manual check that a closing word in a commit message cannot reach the default branch (commit linking off, or squash messages built from the PR title only). `UNVERIFIED — manual verification required` until confirmed. |
| Path branches / repository | Every path branch exists on the remote (FAIL otherwise) and blocks force pushes and deletion (WARN when allowed; UNVERIFIED when protection is unreadable). |
| Spine gate / entry branch | With a spine and an entry branch that is not the default: the existing gate expectations apply to the entry branch. FAIL when `validate-spine` is required on another path branch and the installed workflow predates the entry-branch check, since every promotion carrying an amendment would then fail it. |
| Release automations / team | The existing row, widened: with release tracking on or a multi-row path, the manual check also confirms that no Linear Releases automation lands in a path status. Still `UNVERIFIED — manual verification required`, since no documented field reads release automations. |
| Loops / team and workspace | Informational: lists the loops on the team and the workspace (`Team.loops`, `Organization.loops`) with their triggers, so a loop that writes statuses on the path is visible. A loop's backward move is a hold and its move past the evidence is reported as ahead of evidence (section 4); neither needs a separate rule. |
| Shared team / team | Informational: lists the team's branch rules, which apply to every repository linked to this team, including repositories that do not use this plugin. A repository whose path disagrees with them shows a path-automation FAIL, with `Status driver: action` named as the next step. |

### 11. Text that changes

- `references/fundamentals.md`: the GitHub integration rule changes from "never set them manually" to "never set a status ahead of its evidence", naming the Action, repair, and promotion reconciliation; Completion scope defines merged, closed, the path, and the driver, and which "Done" existing text means; the release-scope sentence per section 8; the escalation criteria name the Action as their deterministic tooling. The section count stays as it is.
- `skills/linear-tracking/SKILL.md`: the Start, Resume, Finish, and Advance a release stage rows, Finish once, and the to-spec parent paragraph, per sections 1, 6, 8, and 9; the integration-off status sentences and "Report pending review as pending, not Done", per section 2; and the `implement-spec` row's "a blocker already merged into the integration branch counts as closed", which becomes a merged rule read from Git and is named as one.
- `templates/issue-tracker.linear.md`: the new section with a placeholder row, release record, driver, and also-merged line; Status flow, including "Without it, set states yourself at each transition", per section 2; Completion, the blocker rule, Ready for Dev's evidence and the feature pattern's "while an implementation issue it depends on is open", the "Closing the parent" bullet, the retirement trigger, and the "Branches carry the identifier" bullet's integration-branch blocker, which counts as closed today and becomes merged read from Git.
- `references/pr-review.md`: "without it use the configured review state" gains the section 2 qualification for merge statuses.
- The entry-branch rules in section 1's "Entry branch and the default branch" table, across every file that table names, including `templates/spine-merge-queue.yml` and `templates/validate-spine.py` (the run-time entry-branch check) and `skills/setup-spine/SKILL.md`.
- Checks that read closed-ness from the state type and must read merged per section 1: `templates/wayfinding-section.linear.md` (closed and unblocked, since a decision ticket's blocker can be an implementation issue at a non-final path status), the frontier and open-blocker recipes in `references/graphql.md`, and orient-spine's open blockers. Retrofit preserves a hand-rolled Wayfinding section verbatim, so such a section keeps reading closed-ness from the state type; migration reports that as a flag for your human partner rather than rewriting it.
- Shipped examples and README: `docs/examples/issue-tracker.powertrain.md` ("The default merge-to-Done rule stays", conditional on a one-row path as in section 10) and any other example stating that rule; the README's non-goal "the plugin does not read or write releases", which becomes "writes no releases; the status Action reads tags, GitHub Releases, or deployments as a path's release record".
- `skills/setup-linear-tracking/SKILL.md`, `skills/migrate-linear-tracking/SKILL.md`, `references/migrate-retrofit.md`, `references/settings-validation.md`, `skills/validate-linear-settings/SKILL.md`, `skills/orient-spine/SKILL.md`, `references/graphql.md` (issue history, PR attachments, the client-credentials token and its team check, the Action's writes, the loops listing).
- New `templates/status-action.yml` and `templates/status_action.py`, with tests beside `tests/test_validate_spine.py`; README sections for the Action, the Linear OAuth app, and the secret.
- No new skill, so no skill registration changes; the release bumps the version in both plugin manifests and the marketplace file, per AGENTS.md.

## Delivery

- **Phase 1, statuses without people:**
  - the script and the workflow;
  - the contract's path section, with release record, driver, and also-merged line;
  - the merged and closed keying: blocker rule and closed-ness checks, Ready for Dev, to-spec parent, retirement trigger, finish;
  - the Status flow repair rule;
  - the entry-branch rules (to-spec, links, retirement, spine gate), because a repository whose entry branch is not the default needs them from its first multi-row path;
  - setup and migration installing the Action;
  - the validation rows.
- **Phase 2, sessions:** session-side reconciliation before decisions, orientation's "Awaiting promotion" and warnings, and the optional link check.

Each phase ships as its own PR. Phase 1 alone meets the goal.

**Open before building.** Confirm whether Linear's revocation endpoint revokes a client-credentials token, which decides the token budget in section 5. On a live team, confirm that `IssueHistory`'s `createdAt`, `fromState`, and `toState` (platform facts) give each status change as the hold read needs; the schema documents them, but no status change has been read through them yet. For path records, confirm that `issues:create` allows creating and updating an attachment (if not, the app needs `write`, which widens what a leaked secret allows), that an attachment created again with the same URL replaces the earlier one, and that Linear's PR attachments say whether each PR is open, merged, or closed and whether it closes or only contributes to the issue.

## Calls made in drafting

These were settled while writing, not by your human partner; check them while reading. Items marked (review) changed after the 2026-10-28 review; items marked (research) came from the 2026-10-30 research note; items marked (second review) changed after the 2026-11-02 review.

- Every step before the last is in `started`; only the last is completed; the path's last status and the release ladder's Done may differ.
- Holds are defined by direction, not by who made the change, and only changes after the latest evidence merge count, so a later PR's merge ends one (review).
- Evidence PRs link with a closing word or the head branch name; non-closing words, `skip` or `ignore`, and revert PRs never count; a stacked PR counts once its change reaches a path branch (review).
- Squash- and rebase-merged hops are chained, not declared unsupported.
- A multi-row path requires the Action and defaults to the `action` driver; its default merge rule must be no action, a FAIL rather than a WARN (review).
- An issue whose closing-linked PRs span repositories advances through path records that each repository's Action keeps on the issue in Linear, not through a GitHub credential that reads other repositories; disagreeing non-final statuses and a missing record hold it, and when every part has finished with different completed statuses the repository whose name sorts first writes (second review; replaces "reported, not advanced" from the first review).
- Merged is read from Linear through this path's statuses plus an "Also merged on this team" list; an unrecognized status counts as not merged (review).
- Retirement triggers at merged, not at Done.
- Path branches must never be rewritten; validation warns when a path branch allows force pushes or deletion.
- Shared teams are handled by a per-repository Action reading its own contract, not by a hosted GitHub App.
- The Action is copied into each repository (the `validate-spine` precedent), not referenced as a reusable workflow from this repository; Python, standard library only.
- Merges are detected through pushes to path branches, not `pull_request` events, so no PR code runs with the secret.
- Every run is a full sweep over a 30-day lookback and the issues at non-final path statuses; events only decide when it runs (review).
- Every run reads the contract and script from the entry branch's tip (review).
- The schedule runs every 6 hours by default, not hourly, to limit Actions minutes and Linear tokens (review).
- Linear access uses client credentials with `read,issues:create`, minted per run, in the most restricted secret store the plan offers (review).
- The Action writes statuses, path records (second review), and the Ready for Dev line only, and Ready for Dev only when the evidence block exists and the stage is mapped; causes and reports go to the job summary, which names identifiers and statuses only (review).
- Draft, open, and review statuses stay with Linear under either driver.
- The link check is opt-in, off by default, and moves to phase 2 (review).
- Linear Releases is dropped as a release record source (review).
- The entry-branch rules move into phase 1 (review).
- The previously drafted `sync-promotions` skill is dropped; the Action's manual run replaces it.
- Linear Releases and Loops are recorded as considered and not used; a `Linear release pipeline` release-record source waits until a repository whose promotions are never squash-merged needs it (research).
- The configured team is granted to the Action's app explicitly, public or private, and each run checks that it can read the team before evaluating any issue (research).
- Validation widens the release-automation check to path statuses and lists the team's and workspace's loops (research).
- Holds are judged by the direction of the move alone, against the order, with no "at that moment" comparison Git cannot compute; any forward move ends one, and Needs Human is how a person keeps an issue back (second review).
- A to-spec parent is capped by every sub-issue that is not canceled, so an unmerged sibling stops it (second review).
- Evidence that never reaches a path step is reported; the PR listing reaches back as far as the oldest issue at a non-final path status, and an issue with no PR here is another repository's, not an evaluation failure (second review).
- A multi-row path requires the team's default merge rule to be no action, whatever state another rule would land in (second review).
- The spine workflow and validator read the entry branch at run time instead of having it rendered in, so the file stays identical everywhere and migration's comparison keeps working (second review; the reviewer suggested a rendered placeholder).
- Migration compares the installed status Action files with the rendered templates, as it does the gate files (second review).
- A tag release record accepts `except <pattern>` to leave out prerelease tags (second review).

## What is left to the builder

Exact section and sentence wording; the table's placement in the contract; the GraphQL recipes for issue history and PR attachments; how merge commits and associated PRs are queried; the cause messages and job-summary format; how the workflow renders its filters from the contract; the path record's URL, title, and metadata format; how a deployment is matched to its workflow run; the lookback default's tuning; scenario fixtures; contract-test assertions in the style of `tests/test_completion_scope_contract.py`.

## Acceptance

`tests/promotion-path-scenarios.md` covers:

1. Simple repository whose merge Linear closes: the Action finds nothing to change.
2. Simple repository whose merge Linear misses (repository not covered, so no attachment exists; or a no-action rule on the entry branch): the push run sets Done and records the cause in the job summary. A PR that only says `Part of <ID>` is not evidence for that issue.
3. `staging`, `main`, release: the feature PR moves the issue to In Staging; the promotion merge's push run moves it to In Main; a matching tag's run moves it to Done. No session is involved.
4. Squash-merged promotions over two hops (`dev`, `staging`, `main`) and then a tag: the carrier chain reaches each step.
5. Hotfix PR into `main`: the issue enters at In Main and counts as having reached `staging`.
6. Two linked PRs, one still open: not advanced, and the open PR is reported with its age.
7. A person moved the issue back after its merge: the hold is preserved and reported; the Action's own earlier repair of the same issue is not a hold.
8. A follow-up PR with `Fixes <ID>` on an issue at In Staging, under each driver, for both possible Linear behaviors. If Linear's open rule moves the issue back, it is held while the PR is open and returns to In Staging once the PR merges into `staging` (under `action`, through the Action). If it does not, the issue stays at In Staging, is reported as `path ahead of evidence` while the PR is open, and is never moved back.
9. A stacked PR merged into a feature branch that later squash-merges into `staging`: the issue reaches In Staging.
10. Status ahead of evidence: reported, not moved.
11. Release-scope feature whose implementation sub-issues reach In Staging: with an evidence block and Ready for Dev mapped, the Action records Ready for Dev with the PR references and sets the mapped status, appearing in Linear as the app; without a block it reports and writes nothing; it never touches later stages.
12. Closing word in a squash commit message on a multi-row path: validation reports the exposure.
13. Promotion PR that a person gave `Fixes` lines: the plugin moves nothing backward; a backward move by Linear holds the issue until the promotion merges, and the issue then advances.
14. Migration of an existing contract: the Action is proposed; no section means no contract edit; a detected branch rule produces a path proposal with the Action and its sentence set; a spine gate required on `main` with a `staging` entry gets a manifest item adding the gate on `staging`, and the gate-file comparison proposes the updated workflow and validator.
15. A blocker at In Staging clears the work it blocks; a blocker in another repository at a status listed under "Also merged on this team" clears it; one at an unrecognized status is reported and stays open.
16. Retirement triggers at merged in a multi-row path; a to-spec parent whose sub-issues were all canceled is reported, not moved.
17. `main` default with `staging` entry: the to-spec spec lands on `staging` and ticket branches start there; a spine amendment PR targets `staging` and the merge gate is verified there; a promotion carrying the amendment merges into `main` without the gate blocking it; completion links use `staging` paths or permalinks.
18. Two repositories on one team: A runs `staging`, `main`, release; B runs `main` to Done. Both use `Status driver: action`, and the team's merge rules for `staging` and `main` are no action. A hotfix into A's `main` lands at In Main; a PR into B's `main` lands at Done; validation FAILs a third repository on the team still driven by `linear`.
19. An issue with closing-linked PRs in both repositories of scenario 18. B's PR merges first: B records its part at Done and sets no status, since A's PR is still open. A's PR merges into `staging`: A records In Staging and sets In Staging, since B's part is at its last step. A's promotion sets In Main; A's tag reaches Released; both parts are now at their last steps with different completed statuses, and only the repository whose name sorts first writes its last status. With B's PR still open, nothing advances. With B lacking the Action, A reports `no record from <B>` and the issue waits. With A at In Main and a third repository's part at a different non-final status, nothing advances and both report `paths disagree`.
20. Linear unavailable during a push run: the run fails visibly; the next run completes the advances, each applied once.
21. Three merges seconds apart: GitHub cancels the middle pending run; the last run's sweep advances all three issues, each once.
22. A tag created by a release workflow with `GITHUB_TOKEN`: the `workflow_run` trigger runs the release step; without it configured, the next scheduled run does.
23. A revert PR of an evidence PR, carrying the original identifier in its head branch: not counted as evidence.
24. Manual dry run: lists the advances it would make and writes nothing.
25. Action not installed: validation WARNs on a one-row path and FAILs on a multi-row path; orientation reports it; a session's finish read-back still repairs its own merged issue.
26. Each run requests a client-credentials token with the fixed scopes, its writes appear as the app, and a 401 mid-run leads to one new token request. With the configured team public but not granted to the app, the run fails before any write and names the missing grant.
27. Link check enabled (phase 2): a PR into the entry branch with no linked issue fails the check; disabled by default.
28. A team with a Linear Releases automation that sets In Main and a loop with a pull-request trigger: validation's release-automation check names the path status for manual verification, and the loops row lists the loop and its trigger.
29. A revert PR whose description carries `Fixes <ID>`: whatever Linear does with it, the Action counts no evidence from it; a backward move it causes is a hold.
30. A to-spec parent with three sub-issues, two merged into `staging` and the third's PR open: a sibling's PR carrying `Fixes <parent-ID>` merges; the parent does not move and is reported as `parent ahead of sub-issues`; once the third sub-issue merges into `staging`, the parent moves to In Staging.
31. After a merge Linear missed, a person moves the issue from Todo to In Progress: that is not a hold, and the next run sets the evidenced status.
32. An evidence PR merged into an integration branch that is then abandoned: reported as `path evidence off-path` with its age; the issue does not advance.
33. A repository the integration does not cover, with an issue at In Staging for 45 days: the PR listing reaches back to when the issue entered a path status, finds its evidence, and the run succeeds. Another repository's issue at a shared path status, with no PR here, is left alone rather than reported as evidence unavailable.
34. A multi-row path whose team default merge rule lands in a legacy Merged `started` state: validation FAILs.
35. A promotion into `main` carrying a spine amendment while `validate-spine` is required on `main`: the current workflow passes it without validating; a copy older than the entry-branch check would fail it, and validation FAILs that setup. Running `setup-spine` and then migration proposes no gate-file change.
36. A `deploy workflow <name> to production` release record: a deployment to production by another workflow does not reach the release step; one from the named workflow whose `sha` contains the carrier does.
37. Integration off, the Action installed, a multi-row path: a session that sees its PR merge sets the entry status, never Done, and the Action carries the issue onward.
38. An installed `status_action.py` older than the plugin's template: validation WARNs and migration proposes the replacement.
39. Release record `tags matching v* except *-*`: `v1.3.0-rc.1` does not reach the release step; `v1.3.0` does.

The script's unit tests (fixture repositories with merge-commit, squash, and rebase hops, and stubbed Linear and GitHub responses) and the static contract checks run locally; live Linear, a live repository with the Action installed, and both agent environments remain separate acceptance.

## Deviations

- **Parents the Action follows (2026-11-12):** section 9 caps only to-spec parents. Merging main's team-scope release (#15) made two changes necessary. A to-spec parent now also needs its `Spec:` permalink to name this repository, so `is_to_spec_parent` checks the permalink's `owner/name` against the running repository, case-insensitively. #15 also has a session ask a person whether any other implementation-scope parent is complete once its last sub-issue merges, and set the entry status only on their instruction. On a multi-row path such a parent then had no evidence to advance on, so the Action now applies the same cap to any implementation-scope parent that already sits at a path status: it follows its sub-issues from there and is never moved before a person sets that status.
- **Approved parents narrowed (2026-11-13), after review:** "at a path status" alone also caught issues whose own PR put them there and another repository's to-spec parents. An approved parent is now one with no PR of its own in this repository and no `Spec:` permalink naming another repository. The approval (the change into the entry status from below the path or from outside the order) is not read as a hold; a later backward move still is. A to-spec parent naming another repository is reported as `spec in another repository: <ID> (<owner>/<name>)` once its sub-issues have merged or been canceled, so a renamed or transferred repository does not silently stop moving its parents.
- **Approvals and foreign parents (2026-11-13), after a second review:** dropping the approval also dropped a forward change that ended an earlier hold, and left an approval into a later path status read as a hold. The approval is now kept and read as a forward change: any change into a path status from outside the order or from no named status. An approved parent also needs no open or merged PR linked in another repository, so a parent another repository's PR put on the path stays that repository's to move. Another repository's to-spec parent that a person set at a path status now follows its sub-issues and is reported on each run rather than stuck silently. The report names the issue only (`spec in another repository: <ID>`), since job summaries can be public, and skips release-scope parents, parents whose Linear status already reads merged, and sub-issues merged only into a branch off the path. A status rewritten during the run is decided again with the same approval reading.
- **Approved parents, third review (2026-11-13):** the check for another repository's PR also caught this repository's `Part of` PRs, which the contract puts on every sub-issue's PR and Linear attaches to the parent, so approved parents never moved. It now looks only at other repositories, and also at their path records with a part; a `Part of` PR from another repository still stops the parent, which then waits for that repository. Only the first change onto the path reads as the approval, so a later move back through Needs Human or with no named status is a hold. Approved parents are followed only in the configured project, like to-spec parents, and the contract says so. Approval is read from what Linear shows: an issue another repository's Action moved onto the path, with neither an attachment nor a path record here, looks approved, so a team shared by several repositories keeps the GitHub integration on. The foreign spec report now reads sub-issues the run had not read and skips a parent with an open or merged PR from the spec's repository.
- **Approved parents, fourth review (2026-11-13):** treating every PR attached here as a `Part of` PR let a parent whose own PR was linked by hand, without a closing word, read as approved and move past that PR. A PR attached here now counts as a sub-issue's only when it closes one of the parent's sub-issues or names the parent with `Part of`; any other open or merged one is the parent's own work and stops the approval. Repository names in this check compare exactly, as the spanning rule does. A parent reopened below the path (In Progress, for example) and approved again is a new approval rather than a hold. The foreign spec report no longer lets old-name attachments silence it after a rename: a sub-issue merged by a PR here always reports. It skips a sub-issue gone from Linear, and a failed Linear read leaves the parent unreported instead of failing the run. An approved parent renamed in this way still meets the spanning rule and reports `spans repositories: <ID> (no record from <repository>)` until a person resolves it.
- **Approved parents, fifth review (2026-11-13):** `Part of` is now parsed like a closing word (a markdown link, a Linear URL, a colon, a list), and a revert attached to a parent is not its own work. Any other PR attached here that is not a sub-issue's, such as one that only says `Refs`, still keeps the parent from following its sub-issues, but is reported as `parent not followed: <ID> (PR #<number>)` rather than left silent; the contract no longer says such a parent moves on that PR's evidence, since a PR without a closing word is never evidence. A person's approval reads as a forward change for every parent that follows its sub-issues with no PR of its own, this repository's to-spec parents included, so an attached `Refs` PR or another repository's PR no longer turns a to-spec parent's hand approval into a hold. A report line repeated for one issue in a run (the issue read at two moments) is printed once.
- **Sixth review (2026-11-15):** the carrier chain keeps every carrier instead of replacing it, so a hotfix merged into `main` and then squash-merged back into `staging` still reaches `main` (and the release) through its own merge commit; replacing the carrier left it at In Staging and reported the path ahead of its evidence. The Action's Ready for Dev write now also requires that no later stage's line is ticked and that the issue is not started, In Progress, In Review, or at a path status; Needs Human (a pending human answer) or any other status is reported as `at <status>` rather than overwritten. A contract rendered before release tracking existed, with no completion-scope section, parses with no mapped stages and Done as the one-row path's status instead of failing every run. The spine validator reads the entry branch from an unbackticked first row as the Action does. `Part of` may span a line break before the identifier.
- **Seventh review (2026-11-15):** a step the tip already reaches still collects the squash merges of other path branches into it, so a squash promotion further on that carries only such a merge still reaches its step; feature PRs into a reached step are not scanned, which keeps pull-ref fetches to the unreached case. `Part of` allows one line break before the first identifier and no blank line, since reaching further there is the unsafe direction for an approved parent. Ready for Dev's `at <status>` and later-stage reports (now `<stage> ticked before Ready for Dev`) are given only while the line is unticked; a ticked line is a recorded stage, and the rest is a session's. With `Release tracking: off` no issue is release scope whatever its labels, as the contract's section says. The spine validator reads the Promotion path section as the Action does (indented rows, fenced code skipped, ending at a level 1 or 2 heading). Migration's Status Action item writes the one-row section when the team's completed state is not named Done and no completion-scope section names it, because the Action's default is `Done`.
- **Live run (2026-11-17):** Linear merges consecutive status changes by the same actor into one `IssueHistory` entry, from the first change's source to the last change's target, with `createdAt` at the first change and `updatedAt` at the last. The hold read dated entries by `createdAt`, so a move back made after the merge but merged into an entry begun before it was ignored. Entries are now dated by `updatedAt` (the lookback window still starts from `createdAt`, the earliest change), and an entry that ends where it started (In Progress to In Review and back) holds when it lands below the evidenced step, since its last change was backward. A merged entry whose net direction is forward but whose last change was backward still reads as forward; history cannot show it.
- **Live run, app access (2026-11-17):** "An admin grants the app the configured team" (sections 5 and the platform facts) has no settings page behind it. A client-credentials app that was never installed could not read the private team PER (`Entity not found: Team`); after one install through the OAuth consent URL with `actor=app`, `team(id:)` read it by UUID and by key. The README and setup now give that install step, and note that Linear's form requires a redirect URL that only the install uses.
