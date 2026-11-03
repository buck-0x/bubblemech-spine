# Linear's AI and agent features against the promotion-path Action

Date: 2026-10-30
Subject: [`docs/specs/2026-10-27-promotion-path-design.md`](../specs/2026-10-27-promotion-path-design.md) ("the spec")

Every source was read on 2026-10-30. Where a page carries its own date (changelog entries, blog posts, schema commits), that date is given with the citation. The [Sources](#sources) table lists each source with both dates. Claims come from Linear's own docs, changelog, pricing page, developer docs, GraphQL schema, and Linear's open-source release tooling; anything found only in a secondary source is marked **unconfirmed**. Nothing here was exercised against a live Linear workspace.

## Question

The spec plans a GitHub Action in each repository that moves Linear issues along a promotion path (for example: merged to `staging`, then In Staging; promoted to `main`, then In Main; tagged release, then Done) from Git evidence. It does this because Linear's GitHub integration never moves issues on promotion PRs, and its branch rules are team settings. Could Linear's own AI and agent features, or another native Linear feature, do all or part of this job, so that correct statuses depend neither on a person nor on a custom Action?

## Short answer

- **Replace: no.** No Linear AI feature runs on branch pushes, tags, GitHub Releases, or deployments. The only AI feature with GitHub triggers is Loops. Its pull-request triggers (merged, labels, commits pushed to a PR, checks) can be scoped per repository, but each run is an LLM run: billed per run from a prepaid AI-credit balance that pauses when it runs out, and with no forward-only, evidence, or hold guarantees.
- **Nearest native mechanism, and it is not AI: Linear Releases** (Business and Enterprise). Give each repository one pipeline per environment, sync each pipeline from that repository's CI with Linear's own release Action, and filter release automations by pipeline. That moves issues per repository on promotion and on release. It finds promoted issues when promotions are merge commits or rebases, but not when they are squash-merged, and Linear documents no forward-only rule for it.
- **Complement:** Releases could be a release-record source, or an alternative driver for simple paths. Loops could add judgment work around the Action, such as explanations and triage. Neither replaces the Action's deterministic evidence chain, holds, repair of missed merges, to-spec parents, or Ready for Dev.
- **Branch rules are still team-scoped**, with no repository field (schema dated 2026-10-28), so the shared-team problem behind the `action` driver stands.

## Feature inventory

"Unattended status writes" asks whether the feature can change an issue's status with no person starting it.

| Feature | What it does | Triggers | Unattended status writes | Plan / beta | Source |
|---|---|---|---|---|---|
| Linear Agent (chat, `@Linear` in comments, Slack, Microsoft Teams) | Answers questions; creates and updates issues, projects, documents on request | A person's prompt | No: acts when prompted, within the prompting user's permissions | All plans. Launched as public beta 2026-03-24; current docs and pricing carry no beta label | [docs/linear-agent](https://linear.app/docs/linear-agent), [changelog 2026-03-24](https://linear.app/changelog/2026-03-24-introducing-linear-agent), [pricing](https://linear.app/pricing) |
| Agent skills | Saved, reusable agent workflows (personal or team) | Slash command, or the agent picks one in a conversation | No | All plans | [docs/linear-agent](https://linear.app/docs/linear-agent) |
| Loops (replaced the March 2026 "Automations") | Background Linear Agent runs that follow natural-language instructions | Schedule (hourly to yearly); Linear events on issues, projects, initiatives, cycles, releases, teams; GitHub PR events in selected repositories; public Slack messages; inbound webhook | Yes, when its instructions and access allow it; an LLM decides each run. No trigger for pushes, tags, GitHub Releases, or deployments | All plans; requires AI credits (typically $0.07 to $0.20 per run) | [docs/loops](https://linear.app/docs/loops), [docs/ai-credits](https://linear.app/docs/ai-credits), changelog [2026-07-20](https://linear.app/changelog/2026-07-20-introducing-loops), [2026-10-22](https://linear.app/changelog/2026-10-22-slack-and-github-loops) |
| Triage loops | Loops attached to one team's triage | Issue enters triage and matches conditions | Only for triage issues | As Loops; the team must have triage enabled | [docs/loops](https://linear.app/docs/loops) |
| Triage Intelligence (formerly Product Intelligence) | Suggests team, project, assignee, labels, duplicates, and relations; can auto-apply per property | Issue enters triage; manual "Find Suggestions" | No: status is not a suggested property | Business, Enterprise | [docs/triage-intelligence](https://linear.app/docs/triage-intelligence), [changelog 2025-09-19](https://linear.app/changelog/2025-09-19-auto-apply-triage-suggestions) |
| Coding sessions | Linear Agent implements an issue in a cloud sandbox and opens a PR | Delegation, chat, or a Loop | No direct effect: the PR's status effects come from the GitHub integration | All plans; requires AI credits | [docs/coding-sessions](https://linear.app/docs/coding-sessions), [changelog 2026-08-20](https://linear.app/changelog/2026-08-20-coding-environments) |
| Code Intelligence | Lets Linear Agent read connected repositories to answer questions | A prompt, or a Loop with Read code access | No (read only) | Business, Enterprise. Public beta 2026-05-14; current docs carry no beta label | [docs/code-intelligence](https://linear.app/docs/code-intelligence), [changelog 2026-05-14](https://linear.app/changelog/2026-05-14-code-intelligence) |
| Linear MCP server | Tools for external agents (Claude Code, Codex, Cursor) to read and write Linear | The external agent's session | Only inside a session someone started (the plugin's current path) | All plans ("MCP access") | [docs/mcp](https://linear.app/docs/mcp), [pricing](https://linear.app/pricing) |
| Agent platform ("Linear for Agents": app users, delegation, AgentSession, AgentActivity) | Third-party or self-built agents act as app users | Mention, delegation, prompts (AgentSessionEvent webhooks); Linear data-change webhooks | Your app can write; Linear supplies no Git push, tag, or deployment events | All plans; agents are not billable seats | [developers/agents](https://linear.app/developers/agents), [docs/agents-in-linear](https://linear.app/docs/agents-in-linear) |
| AI writing aids (discussion summaries, agent-assisted project updates, generated release notes, AI-filled `{TEAM}-NEW` issues) | Summaries and drafts | Various; mostly user actions | No | Mixed (AI-filled `{TEAM}-NEW` issues need Business or Enterprise) | [docs/github](https://linear.app/docs/github), [docs/releases](https://linear.app/docs/releases), [changelog 2026-06-18](https://linear.app/changelog/2026-06-18-agent-assisted-project-updates) |
| Pulse | Feed and daily or weekly summaries of project and initiative updates | Schedule | No | All plans | [docs/pulse](https://linear.app/docs/pulse) |
| Linear Asks | Intake from Slack, email, and web forms | Incoming requests | No role in Git status | Business and up per pricing | [pricing](https://linear.app/pricing) |
| *Not AI:* Releases | CI-reported releases per pipeline; release automations set issue status when a release completes | CI sync through Linear's release CLI or Action | Yes: a fixed rule, filterable by pipeline | Business (15 pipelines), Enterprise (unlimited) | [docs/releases](https://linear.app/docs/releases), [changelog 2026-04-30](https://linear.app/changelog/2026-04-30-releases) |
| *Not AI:* GitHub PR and commit automations (the baseline) | Status on draft, open, review, mergeable, merge; commit magic words | GitHub PR events; pushes, when commit linking is on | Yes; a team setting keyed by target branch | All plans | [docs/github](https://linear.app/docs/github) |

## Findings

### 1. What exists now

- **Linear Agent** launched 2026-03-24 as a public beta for all teams, built into Linear and available in Slack and Microsoft Teams. It has skills and "Automations" (agent workflows when issues enter triage), and Automations were limited to Business and Enterprise ([changelog 2026-03-24](https://linear.app/changelog/2026-03-24-introducing-linear-agent)). Today's docs describe it working "within your existing permissions" and say it is on by default ([docs/linear-agent](https://linear.app/docs/linear-agent)). The pricing page lists it on every plan with no beta mark ([pricing](https://linear.app/pricing)). I found no changelog entry announcing general availability; a third-party tracker claims GA in week 26 of 2026 (**unconfirmed**).
- **Loops replaced "Automations."** Linear introduced Loops on 2026-07-20 as "a new way for Linear Agent to take on recurring work", available on all plans and billed in AI credits ([changelog 2026-07-20](https://linear.app/changelog/2026-07-20-introducing-loops); [blog post, 2026-07-20](https://linear.app/now/introducing-loops)). The coding-sessions docs now point their "Agent automations" section at Loops ([docs/coding-sessions](https://linear.app/docs/coding-sessions)). A third-party pricing tracker says the Business plan's "Agent automations (beta)" line was replaced by Loops in 2026 week 31 (**unconfirmed**, but consistent with the primary sources). Later expansions:
  - [2026-09-14](https://linear.app/changelog/2026-09-14-loops-for-product-management): project, initiative, cycle, and issue-change triggers, including issue status changes; document edits; Slack posts.
  - [2026-09-24](https://linear.app/changelog/2026-09-24-new-controls-for-linear-coding-agent): team triggers.
  - [2026-10-22](https://linear.app/changelog/2026-10-22-slack-and-github-loops): Slack and GitHub triggers, loop templates, reasoning levels.
- **Triage Intelligence** is the renamed Product Intelligence. It launched as a Technology Preview on 2025-08-14 and gained auto-apply on 2025-09-18 ([changelog 2025-08-14](https://linear.app/changelog/2025-08-14-product-intelligence-technology-preview), [2025-09-19](https://linear.app/changelog/2025-09-19-auto-apply-triage-suggestions)). `/docs/product-intelligence` redirects to [docs/triage-intelligence](https://linear.app/docs/triage-intelligence).
- **Agent platform:**
  - Linear for Agents (2025-05-20) made agents first-class app users ([changelog 2025-05-20](https://linear.app/changelog/2025-05-20-linear-for-agents)).
  - The Agent Interaction Guidelines and the Agent Interaction SDK developer preview (2025-07-30) added delegation, AgentSession, and AgentActivity ([changelog 2025-07-30](https://linear.app/changelog/2025-07-30-agent-interaction-guidelines-and-sdk)).
  - 2026-06-18 added the Vercel Eve agent framework and OAuth app manifests ([changelog 2026-06-18](https://linear.app/changelog/2026-06-18-agent-assisted-project-updates)).
- **MCP:** Linear's hosted MCP server dates from 2025-05-01 ([changelog 2025-05-01](https://linear.app/changelog/2025-05-01-mcp)). Since 2026-04-23, Linear Agent can itself connect to external MCP servers ([changelog 2026-04-23](https://linear.app/changelog/2026-04-23-linear-agent-mcp-support)).
- **Not found:** no AI feature called "Rules." "Triage rules" exist as a Business-and-up feature on the [pricing](https://linear.app/pricing) page and act on triage intake, not Git events. No "Linear Agent" acts on its own outside Loops: chat, comments, and skills all wait for a prompt ([docs/linear-agent](https://linear.app/docs/linear-agent)).

### 2. Status-relevant features in detail

#### Loops (the only AI feature that can write status without a person)

- **Triggers.** Loops run on a schedule, or on supported events on issues, projects, initiatives, cycles, releases, and pull requests, plus new top-level messages in selected public Slack channels and inbound webhooks ([docs/loops](https://linear.app/docs/loops)). Schedules can be hourly, daily, weekly, monthly, or yearly. The GraphQL `WorkflowTriggerType` enum lists `chat, cycle, document, initiative, issue, project, pullRequest, release, schedule, team, webhook` ([schema, commit 8397645, 2026-10-28](https://github.com/linear/linear/blob/8397645bc0a496f68896b18ec6453dddd5e51927/packages/sdk/src/schema.graphql#L54164)).
- **Pull-request triggers.** They need a connected GitHub repository that the workspace lets loops access, code-reading access for the loop, and at least one selected repository ([docs/loops](https://linear.app/docs/loops); [docs/github](https://linear.app/docs/github)).
  - Events: PR creation, ready for review, status changes, reviewers, labels, commits pushed, checks passed or failed, reviews, and comments.
  - "Merged" is a status transition. The docs say plainly: "Merged is a pull request status transition, not a deployment event."
  - Filters exist (the docs show a Labels filter). No target-branch filter is documented.
  - PR-triggered loops cannot use "Run now" and cannot be saved as templates ([docs/loops](https://linear.app/docs/loops)).
  - "Commits pushed" is an event on a pull request. No trigger exists for a push to a branch, a tag, a GitHub Release, a deployment, or a workflow run.
- **Webhook trigger.** An external service can start a loop by POSTing to the loop's URL with a bearer secret. A `Webhook-Id` header deduplicates retries, and a `202` response confirms receipt, not completion ([docs/loops](https://linear.app/docs/loops)). A GitHub workflow could therefore call a loop on a push or tag, but the loop would still be an LLM run.
- **What it can write.**
  - A loop reads and writes only in the teams under its Team access. By default, a workspace-level or public-team loop reaches all public teams; a loop in a private team reaches only that team.
  - "Allow changes outside of triggering entity" must be on before an event-triggered loop can change anything other than the entity that triggered it. That setting does not apply to scheduled loops.
  - The docs' own sample instruction ends "Do not change the issue's assignee or status", which implies that loops can change status. Linear Agent can "create and update work like issues" ([docs/loops](https://linear.app/docs/loops); [docs/linear-agent](https://linear.app/docs/linear-agent)). Not exercised.
- **Determinism.** On every run, Linear Agent "reviews its instructions and determines what should happen next" ([blog, 2026-07-20](https://linear.app/now/introducing-loops)). Reasoning level is configurable: Auto, Low, Medium, or High ([docs/loops](https://linear.app/docs/loops)). Nothing documents forward-only behavior, evidence checks, or idempotence for issue writes. The only deduplication documented is `Webhook-Id` for webhook triggers.
- **Unattended, and dependent on a balance.**
  - Loops run in the background, with run history and failure notifications ([docs/loops](https://linear.app/docs/loops)).
  - They are billed per run, typically $0.07 to $0.20 without a coding session. Failed runs are billable ([docs/ai-credits](https://linear.app/docs/ai-credits)).
  - When the workspace runs out of credits, "Loops pause" until an admin buys more or enables auto top-up ([docs/loops](https://linear.app/docs/loops)).
  - Spend limits at workspace, user, or loop level also pause usage when reached ([changelog 2026-10-08](https://linear.app/changelog/2026-10-08-stacked-pull-requests)).
- **Attribution.**
  - Each run starts a Linear Agent conversation ([changelog 2026-09-14](https://linear.app/changelog/2026-09-14-loops-for-product-management)).
  - In the schema, `IssueHistory.actorId` is null for integration, automation, or system changes. `IssueHistory.botActor` is an `ActorBot`, whose `type` field's description gives `'github'`, `'slack'`, `'workflow'`, and `'ai'` as examples. An internal `workflowMetadata` field names the `WorkflowDefinition` (loop) behind a change ([schema, IssueHistory](https://github.com/linear/linear/blob/8397645bc0a496f68896b18ec6453dddd5e51927/packages/sdk/src/schema.graphql#L20291), [ActorBot](https://github.com/linear/linear/blob/8397645bc0a496f68896b18ec6453dddd5e51927/packages/sdk/src/schema.graphql#L173)).
  - How a loop's status change appears in the UI was not observed.
- **Per-repository scope.** PR triggers name their repositories, so a PR-triggered loop can be scoped to one repository ([docs/loops](https://linear.app/docs/loops)). Limits: 100 loops per team, 500 workspace-level loops, eight conditions per loop ([docs/loops](https://linear.app/docs/loops)).
- **Reading Git topology.** With Read code access, a loop can "inspect code and pull requests" ([docs/loops](https://linear.app/docs/loops)). The docs do not say whether it can test commit ancestry, list tags, or read deployments. An external GitHub MCP connector could provide such tools, but it runs on the configuring user's personal connection ([docs/loops](https://linear.app/docs/loops)).

#### Linear Agent chat, comments, and skills

These act when a person prompts them, within that person's permissions ([docs/linear-agent](https://linear.app/docs/linear-agent)). For this question they are another session fast path, equivalent to the plugin's skills writing through MCP. They are not an unattended driver.

#### Triage Intelligence

Business and Enterprise. When an issue enters triage, it suggests teams, projects, assignees, labels, duplicates, and relations, which can be set to auto-apply per property. Processing takes one to four minutes ([docs/triage-intelligence](https://linear.app/docs/triage-intelligence)). It does not suggest or set status, and it does not look at Git events. Not relevant to promotion.

#### Coding sessions and Code Intelligence

Coding sessions write code and open PRs, on all plans with AI credits ([docs/coding-sessions](https://linear.app/docs/coding-sessions)). Their status effects come only through the GitHub integration. Code Intelligence is read-only question answering over selected repositories, on Business and Enterprise ([docs/code-intelligence](https://linear.app/docs/code-intelligence)).

#### MCP server

The MCP server serves external agents' sessions ([docs/mcp](https://linear.app/docs/mcp)). It has no triggers of its own, so it changes nothing about the spec's problem 3 (statuses that depend on a session).

### 3. Linear Releases and multi-stage promotion

- **Plan and model.**
  - Business allows up to 15 pipelines; Enterprise has no limit ([docs/releases](https://linear.app/docs/releases); [pricing](https://linear.app/pricing)).
  - A pipeline is created "for each product/environment combination." It is either continuous (every sync creates a completed release) or scheduled (a started release collects issues and moves through stages until it completes) ([docs/releases](https://linear.app/docs/releases)).
  - Pipelines are associated with teams, not repositories. They carry an `isProduction` flag, which the schema says distinguishes production pipelines "from staging or development pipelines" ([schema, ReleasePipeline](https://github.com/linear/linear/blob/8397645bc0a496f68896b18ec6453dddd5e51927/packages/sdk/src/schema.graphql#L44492)).
  - Each pipeline has its own access key, used only by CI ([docs/releases](https://linear.app/docs/releases)).
- **Staging as its own pipeline.** Linear's release setup skill tests whether two environments can hold different commits at the same time. If they can, it makes them separate pipelines; a staging that runs ahead of production, or has hotfixes production lacks, is its own pipeline. Stages are reserved for one build moving through gates ([linear-release `skills/linear-release-setup/SKILL.md` at b147a06](https://github.com/linear/linear-release/blob/b147a06516f23de9a84ae65153a3358c01011578/skills/linear-release-setup/SKILL.md)). A `staging` to `main` branch path is therefore two continuous pipelines, plus a third for tagged releases if needed.
- **How issues are detected** ([README](https://github.com/linear/linear-release/blob/b147a06516f23de9a84ae65153a3358c01011578/README.md); [`src/git.ts`](https://github.com/linear/linear-release/blob/b147a06516f23de9a84ae65153a3358c01011578/src/git.ts#L462); [`src/extractors.ts`](https://github.com/linear/linear-release/blob/b147a06516f23de9a84ae65153a3358c01011578/src/extractors.ts#L361)):
  - The CLI runs `git log <last release commit>..HEAD` over all commits, not first-parent only.
  - It extracts identifiers from branch refs, from commit messages (closing and contributing magic words, and subject conventions such as `[ENG-123]`), and from PR numbers.
  - PR numbers come from the commit's title line (`Title (#N)`) or from a `Merge pull request #N` prefix; body lines are deliberately ignored. Linear resolves each PR number to the issues linked to that PR.
  - Linear's [linear-release-action](https://github.com/linear/linear-release-action/blob/1f56b1a6ac2c03f025b860ab58e14e0ec097649c/README.md) wraps the CLI (default CLI version v0.18.0) and supports `sync`, `update --stage`, `complete`, and `dry_run`.
- **What this means for promotions** (my reading of the code; not exercised):
  - A **merge-commit** promotion of `staging` into `main` brings every feature commit into `main`'s scan range, so a `main` pipeline's sync finds each feature PR's `(#N)` and its linked issues.
  - A **rebase** promotion keeps the feature commit titles, so it behaves the same way.
  - A **squash-merged** promotion lands one commit titled after the promotion PR. Under spec section 2, a promotion PR links no issue, and the CLI ignores PR numbers in the message body. Promoted issues are found only if their identifiers appear somewhere the CLI does read, such as a magic word in a feature commit's body that GitHub copied into the squash message. That depends on the repository's squash-message settings.

  The CLI's scan does not look for the carrier chain that spec section 3 builds for squash hops.
- **Release automations.**
  - "Use workflow automations to update issues based on release changes," for example on release completion. Rules can trigger "only on releases in specific pipelines" ([docs/releases](https://linear.app/docs/releases)).
  - Linear recommends a pattern close to the spec's own: a Git automation sets a started "Merged" status on merge, and a release automation marks the issue done once the change has landed ([docs/releases](https://linear.app/docs/releases)).
  - Selection rule: on release completion, Linear updates issues with no linked PRs, and issues with a merged closing PR, as long as no linked closing or contributing PR is still open. Issues linked only through contributing PRs are not updated ([docs/releases](https://linear.app/docs/releases)). This mirrors spec section 3's "several PRs" rule and its exclusion of non-closing words.
  - Releases launched on 2026-04-30 ([changelog 2026-04-30](https://linear.app/changelog/2026-04-30-releases)). A 2026-04-23 fix mentions "release automation updates" under "Workflows" ([changelog 2026-04-23](https://linear.app/changelog/2026-04-23-linear-agent-mcp-support)), and the schema's `WorkflowType` enum includes `release` ([schema](https://github.com/linear/linear/blob/8397645bc0a496f68896b18ec6453dddd5e51927/packages/sdk/src/schema.graphql#L54178)).
- **Per-repository scope on a shared team (inference).** A pipeline's access key lives in one repository's CI secrets, and automations can be filtered by pipeline. Pipelines per repository and step can therefore map, say, repository A's `staging` to In Staging while repository B's `main` maps to Done, on the same team. On Business, a three-step path for each repository caps out at five repositories.
- **Attribution.** A release created through an access key has a null `creator` ([schema, Release](https://github.com/linear/linear/blob/8397645bc0a496f68896b18ec6453dddd5e51927/packages/sdk/src/schema.graphql)). How the status change from a release automation is attributed is not documented. The `ActorBot` type `'workflow'` is plausible but unconfirmed.
- **Not documented:**
  - whether a release automation can move an issue backward (for example, a hotfix back-merged into `staging` after its issue reached In Main);
  - whether it overrides a status a person set;
  - what it does to completed or canceled issues;
  - whether it can trigger on a stage change in a scheduled pipeline (the docs give only completion as the example);
  - whether the API exposes it for reading. `Team.loops` and `Organization.loops` return loop `WorkflowDefinition`s ([schema](https://github.com/linear/linear/blob/8397645bc0a496f68896b18ec6453dddd5e51927/packages/sdk/src/schema.graphql#L47923)); I found no field documented to return release automations.

### 4. Agent and app developer platform

- **Model.** An agent is an OAuth app installed with `actor=app`. It becomes an app user that can be mentioned, delegated issues (as delegate, not assignee), and given team access. It receives AgentSessionEvent webhooks when it is mentioned, delegated an issue, or prompted, and it must reply within 5 seconds. Developing agents costs nothing, and installed agents are not billable users ([developers/agents](https://linear.app/developers/agents); [developers/agent-interaction](https://linear.app/developers/agent-interaction); [docs/agents-in-linear](https://linear.app/docs/agents-in-linear)).
- **No GitHub events.**
  - Linear's data-change webhooks cover Linear models only: issues, attachments, comments, labels, reactions, projects, updates, documents, initiatives, cycles, customers, users ([developers/webhooks](https://linear.app/developers/webhooks)).
  - The schema's `WebhookResourceType` enum adds `AgentSessionEvent`, `Release`, `ReleaseNote`, and permission events, but has no pull request, push, tag, or deployment type ([schema](https://github.com/linear/linear/blob/8397645bc0a496f68896b18ec6453dddd5e51927/packages/sdk/src/schema.graphql#L53219)).
  - An app learns about Git only indirectly: through attachment changes on issues linked to PRs, and through Release events.
- **Would a hosted agent app replace the per-repository Action?** Only by also being a GitHub App, or by receiving GitHub webhooks itself, for pushes, tags, releases, and deployments. That is the hosted service the spec's non-goals defer. The agent platform adds an app identity, which the spec's client-credentials token already provides, and session UI, which a status reconciler does not need.
- **Hosting cost.** Linear charges nothing to build or install an agent ([developers/agents](https://linear.app/developers/agents)). Hosting is yours: Linear's demo agent runs on Cloudflare, and Vercel Eve agents run "on Vercel" or "wherever you run your Eve app" ([changelog 2026-06-18](https://linear.app/changelog/2026-06-18-agent-assisted-project-updates)). A webhook consumer must be a public HTTPS endpoint that answers within 5 seconds. Linear retries a failed delivery 3 times (after 1 minute, 1 hour, and 6 hours) and may then disable the webhook ([developers/webhooks](https://linear.app/developers/webhooks)). The dollar cost depends on the host and was not determined.

### 5. GitHub integration, 2025 to 2026

- **Unchanged:**
  - Status automation remains a team setting that "must be configured for each team."
  - Rules apply to target branches only, accept regex, and can override a default with "no action."
  - The promotion FAQ still says issues linked in earlier PRs are not detected when a branch is merged onward.
  - Commit magic words still move an issue to Done when the commit "reaches the default branch."
  - Magic words in PR comments still do not create links.
  ([docs/github](https://linear.app/docs/github).)
- **Schema confirms team scope:** `GitAutomationState` and `GitAutomationTargetBranch` each belong to a `team`; neither has a repository field ([schema](https://github.com/linear/linear/blob/8397645bc0a496f68896b18ec6453dddd5e51927/packages/sdk/src/schema.graphql#L13964)).
- **New, none of which closes the promotion gap:**
  - PR triggers for Loops ([changelog 2026-10-22](https://linear.app/changelog/2026-10-22-slack-and-github-loops); [docs/github](https://linear.app/docs/github)).
  - Display of stacked PRs, with no status semantics ([changelog 2026-10-08](https://linear.app/changelog/2026-10-08-stacked-pull-requests); [docs/diffs](https://linear.app/docs/diffs)).
  - Merge-queue trigger values in the `WorkflowTrigger` enum.
  - An internal `Deployment` type for deployments of a PR's commits, used for preview links. It is marked [Internal] and is not a status trigger ([schema](https://github.com/linear/linear/blob/8397645bc0a496f68896b18ec6453dddd5e51927/packages/sdk/src/schema.graphql#L10585)).
  - Cursor Origin sync ([changelog 2026-10-22](https://linear.app/changelog/2026-10-22-slack-and-github-loops)).
- **Smaller changes that touch the spec's evidence rules:**
  - "Implements" became a closing word ([changelog 2026-04-02](https://linear.app/changelog/2026-04-02-web-forms-for-linear-asks)), and so did "Linear issue" ([changelog 2026-07-02](https://linear.app/changelog/2026-07-02-initiative-properties)). The docs now list the `complete*` and `implement*` forms and `linear issue` as closing words ([docs/github](https://linear.app/docs/github)).
  - Magic words are now honored in revert PR descriptions ([changelog 2026-04-09](https://linear.app/changelog/2026-04-09-multi-level-sub-teams)).
  - Comments on a not-yet-linked PR now "backfill the issue→PR link via magic-word matching" ([changelog 2026-05-27](https://linear.app/changelog/2026-05-27-linear-diffs)). This probably means a comment event re-runs matching on the PR's title and description, not that comments link; the docs still say comments do not link.
  - Unassigned triage issues stay in triage under Git automations, unless the final merged change closes the issue ([changelog 2026-06-18](https://linear.app/changelog/2026-06-18-agent-assisted-project-updates)).
- **Not found:** multi-branch tracking, an "issue moves when a commit reaches branch X" rule for any branch other than the default (commit linking only), per-repository rules, or deployment-driven status.

## Fit against the spec

| Finding | Spec sections affected | Effect |
|---|---|---|
| Releases with pipeline-filtered release automations can move issues per repository on promotion and on release (merge-commit and rebase promotions only) | Problem 2; Non-goals; Calls made ("Linear Releases is dropped as a release record source"); section 1 release record; section 2 driver; sections 8 and 10 | **Contradicts the wording of Problem 2:** "Linear never moves an issue on a promotion" holds for the GitHub integration, not for Linear as a whole. The spec should either narrow that sentence or record why Releases is not used: squash-merged promotions are invisible to the scan; forward-only behavior and holds are undocumented; Business or Enterprise only; a 15-pipeline cap; one access key per pipeline to store. Possible options: a `Linear release pipeline <name>` release-record source in section 1, or a third driver for repositories whose promotions are merge commits or rebases. The section 10 "Release automations" row should also catch automations that land in *path* statuses, not only Done or a release stage: with both Releases and the Action active, two writers would target the same statuses. |
| Loops are the only AI feature with Git triggers: PR events only; LLM-run; credit-gated | Intent; section 5 ("Why deterministic tooling"); section 4 guards; section 10 | Supports the spec. Loops have no push, tag, GitHub Release, or deployment trigger. They make a fresh LLM decision every run. They pause when credits run out, so correctness would depend on an admin topping up, which conflicts with the Intent. A loop that writes status is a new writer on the team: section 4 already treats backward moves as holds by direction, and reports forward moves past the evidence as `path ahead of evidence`. Section 10 could add an informational row listing the team's and workspace's loops (readable through `Team.loops` and `Organization.loops`), so that a loop writing path statuses is visible. |
| Client-credentials tokens no longer reach public teams outside the app user's selected teams (fix on 2026-10-22); the OAuth page still says "all public teams" | Platform facts (OAuth bullet on team reach); section 5 "Identity and access"; section 10 setup | **Contradicts the platform fact** "Such a token reaches all public teams" ([changelog 2026-10-22](https://linear.app/changelog/2026-10-22-slack-and-github-loops) versus [developers/oauth-2-0-authentication](https://linear.app/developers/oauth-2-0-authentication)). The changelog is newer. Setup should grant the configured team to the app explicitly, whether the team is public or private, and the Action's first run should confirm the token can read that team. |
| The Linear agent platform delivers no GitHub events to apps | Non-goals (hosted App or service); Calls made (per-repository Action instead of a hosted App) | Supports the deferral. An agent app would still need its own GitHub App to see pushes, tags, and releases. |
| Branch rules are team-scoped with no repository field (schema, 2026-10-28) | Constraints; section 2 driver | Confirms the reason for the `action` driver. Nothing newer offers per-repository Git rules. |
| `IssueHistory` has `createdAt`, `fromState`/`toState`, `actorId` (null for integrations and automations), and `botActor` (type examples `'github'`, `'workflow'`, `'ai'`) | Platform facts ("whether issue history identifies the GitHub integration as the actor"); "Open before building" (issue-history fields for the hold read) | A schema-level answer to both open items. Still needs a live check that GitHub-driven changes carry `botActor.type = 'github'`. |
| The closing-word list grew (`complete*`, `implement*`, `linear issue`), and revert PR descriptions now honor magic words | Section 3 (closing words pinned from Linear's docs; revert PRs never count) | The pinned list must come from the current docs page. Linear's own rules may now act on a revert PR that carries `Fixes <ID>`, even though the spec never counts it as evidence. Section 4's holds and the ahead-of-evidence report already cover the effects. |
| Cost | Calls made (6-hour schedule); section 5 | Loops at Linear's typical $0.07 to $0.20 per run cost about $8 to $24 per loop per month on a 6-hourly schedule (120 runs) and about $50 to $144 hourly (720 runs), before event runs and before longer sweeps. This is arithmetic on Linear's stated range, not a measurement. Releases cost nothing beyond the Business or Enterprise seat price. The spec's Action costs GitHub Actions minutes. |

## Unconfirmed / could not determine

- **Linear Agent GA.** No changelog entry announces it; current docs and pricing show no beta label. A secondary tracker claims GA in 2026 week 26 (unconfirmed).
- **Loops:**
  - whether pull-request triggers can filter on target branch;
  - whether a loop with only Read code access can test commit ancestry, list tags, or read deployments;
  - how a loop's status change is attributed in the UI and API (the schema suggests `botActor` and `workflowMetadata`);
  - whether event-triggered loops run in order, or whether two runs can race on the same issue.
- **Release automations:**
  - backward moves, overrides of a person's status, and effects on completed or canceled issues;
  - triggers on stage changes in scheduled pipelines;
  - the exact settings location (the repo's own example and the GitHub docs' settings path suggest team "Workflows & automations");
  - attribution of the status change;
  - whether any public API field reads release automations;
  - the order in which a release automation and a GitHub merge rule fire on the same issue.
- **Release CLI on squash-merged promotions:** behavior on a real repository depends on GitHub's squash-message settings. It was not exercised.
- **Client-credentials scope fix:** whether the 2026-10-22 fix changes how private-team grants work. The OAuth docs page has not been updated.
- **2026-05-27 change:** what "comments ... backfill the issue→PR link" means exactly.
- **Agent-app hosting cost:** depends on the host; not determined.
- **Secondary only:** a pricing tracker reports Business "Agent automations (beta)" replaced by "Loops" (2026 week 31); a tracker reports Linear Agent GA in week 26. Neither is used as a finding.

## Sources

Every source was read on 2026-10-30.

| Source | Own date | Used for |
|---|---|---|
| [docs/loops](https://linear.app/docs/loops) | undated | Loop triggers, PR triggers, webhook trigger, access, credits, limits |
| [docs/linear-agent](https://linear.app/docs/linear-agent) | undated | Linear Agent scope, skills, Loops summary, permissions |
| [docs/agents-in-linear](https://linear.app/docs/agents-in-linear) | undated | Third-party agents, billing, guidance |
| [docs/triage-intelligence](https://linear.app/docs/triage-intelligence) | undated | Triage Intelligence behavior and plan |
| [docs/code-intelligence](https://linear.app/docs/code-intelligence) | undated | Code Intelligence scope and plan |
| [docs/coding-sessions](https://linear.app/docs/coding-sessions) | undated | Coding sessions, "Agent automations" now Loops |
| [docs/ai-credits](https://linear.app/docs/ai-credits) | undated | Per-run Loop cost, credit behavior |
| [docs/releases](https://linear.app/docs/releases) | undated | Pipelines, release automations, CI setup |
| [docs/github](https://linear.app/docs/github) | undated | GitHub automations, branch rules, magic words, Loop PR triggers |
| [docs/diffs](https://linear.app/docs/diffs) | undated | Stacked PRs |
| [docs/mcp](https://linear.app/docs/mcp) | undated | MCP server |
| [docs/pulse](https://linear.app/docs/pulse) | undated | Pulse |
| [pricing](https://linear.app/pricing) | undated | Plan tiers for every feature |
| [developers/agents](https://linear.app/developers/agents) | undated | Agent apps, `actor=app`, cost |
| [developers/agent-interaction](https://linear.app/developers/agent-interaction) | undated | AgentSession webhooks |
| [developers/webhooks](https://linear.app/developers/webhooks) | undated | Webhook models, retries |
| [developers/oauth-2-0-authentication](https://linear.app/developers/oauth-2-0-authentication) | undated | Client-credentials token reach |
| [developers/oauth-actor-authorization](https://linear.app/developers/oauth-actor-authorization) | undated | App actor writes |
| Changelog: [2025-05-01](https://linear.app/changelog/2025-05-01-mcp), [2025-05-20](https://linear.app/changelog/2025-05-20-linear-for-agents), [2025-07-30](https://linear.app/changelog/2025-07-30-agent-interaction-guidelines-and-sdk), [2025-08-14](https://linear.app/changelog/2025-08-14-product-intelligence-technology-preview), [2025-09-19](https://linear.app/changelog/2025-09-19-auto-apply-triage-suggestions), [2026-03-24](https://linear.app/changelog/2026-03-24-introducing-linear-agent), [2026-04-02](https://linear.app/changelog/2026-04-02-web-forms-for-linear-asks), [2026-04-09](https://linear.app/changelog/2026-04-09-multi-level-sub-teams), [2026-04-23](https://linear.app/changelog/2026-04-23-linear-agent-mcp-support), [2026-04-30](https://linear.app/changelog/2026-04-30-releases), [2026-05-14](https://linear.app/changelog/2026-05-14-code-intelligence), [2026-05-27](https://linear.app/changelog/2026-05-27-linear-diffs), [2026-06-18](https://linear.app/changelog/2026-06-18-agent-assisted-project-updates), [2026-07-02](https://linear.app/changelog/2026-07-02-initiative-properties), [2026-07-20](https://linear.app/changelog/2026-07-20-introducing-loops), [2026-08-20](https://linear.app/changelog/2026-08-20-coding-environments), [2026-09-14](https://linear.app/changelog/2026-09-14-loops-for-product-management), [2026-09-24](https://linear.app/changelog/2026-09-24-new-controls-for-linear-coding-agent), [2026-10-08](https://linear.app/changelog/2026-10-08-stacked-pull-requests), [2026-10-22](https://linear.app/changelog/2026-10-22-slack-and-github-loops) | dates as given | Feature history, renames, fixes; read through Linear's changelog feed (`linear.app/rss/changelog.xml`), since the changelog page renders client-side |
| [Introducing Loops (blog)](https://linear.app/now/introducing-loops) | 2026-07-20 | How Loops decide |
| [Linear GraphQL schema, commit 8397645](https://github.com/linear/linear/blob/8397645bc0a496f68896b18ec6453dddd5e51927/packages/sdk/src/schema.graphql) | 2026-10-28 | `GitAutomationState`, `WorkflowDefinition`/`WorkflowTriggerType`/`WorkflowType`, `ReleasePipeline`, `Release`, `IssueHistory`, `ActorBot`, `WebhookResourceType`, `Deployment`, `Team.loops` |
| [linear/linear-release at b147a06](https://github.com/linear/linear-release/tree/b147a06516f23de9a84ae65153a3358c01011578): README, `src/extractors.ts`, `src/git.ts`, `skills/linear-release-setup/SKILL.md` | commit 2026-10-16 | Commit scanning, PR-number extraction, pipeline-versus-stage guidance |
| [linear/linear-release-action at 1f56b1a](https://github.com/linear/linear-release-action/blob/1f56b1a6ac2c03f025b860ab58e14e0ec097649c/README.md) | commit 2026-10-29 | Action inputs and commands |
