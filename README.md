<p align="center">
  <img src="assets/readme-header.jpg" alt="BubbleMech: glass domes and machinery above a city of bridges and waterfalls" width="100%">
</p>

# BubbleMech Spine

Linear tracking and shared project context for coding agents in Claude Code and Codex.

BubbleMech Spine makes Linear the record of what your agents are doing. An agent claims an issue when it starts, stops in a Needs Human state with the exact question when it needs you, and finishes with one summary of what changed and how it was checked. An optional project spine gives every session the same short statement of what the project is for and what it must not break, plus a live briefing of what is in flight.

It works alongside the planning framework you already use, including [mattpocock-skills](https://github.com/mattpocock/skills) and [superpowers](https://github.com/obra/superpowers), or none at all.

> **Formerly `linear-tracking`.** The skill names are unchanged. If you installed the old plugin, uninstall it, install `bubblemech-spine` as below, then re-run `migrate-linear-tracking` in each tracked repository so its `AGENTS.md` pointer names the new Codex namespace. If you copied the home block into a home repository, copy it again from `templates/home-block.agents.md`.

## How it works

1. **Set up once per repository.** `setup-linear-tracking` finds the repository's Linear project, derives the team from it, adds the labels and Needs Human state the team is missing, and writes the tracker contract, `docs/agents/issue-tracker.md`, plus a short pointer in `AGENTS.md`. You see every file before it is written.
2. **Work as usual.** When an agent starts, pauses, resumes, or finishes work in a configured repository, the `linear-tracking` skill applies the contract: it re-reads the issue, moves it to In Progress, names the branch after it, asks in Needs Human when it is blocked, follows required PR reviews, and leaves one completion comment with the verification and commit SHAs.
3. **Plan with your framework.** Tracker-aware skills such as `to-spec`, `to-tickets`, `triage`, and `wayfinder` read the same contract, so a spec becomes a parent issue that links to the committed spec, tickets become sub-issues with `blocks` edges, and nothing upstream is patched.
4. **Keep sessions oriented (optional).** `setup-spine` writes `docs/agents/spine.md`: ID-stable statements of purpose, constraints, architecture, and vocabulary. `orient-spine` adds the live picture from Linear and Git before a session plans or picks up work, and `amend-spine` changes the spine only at defined events.
5. **Let Git move statuses (optional).** A GitHub Action that setup can install sets issue statuses from merges, promotions between branches, and releases.

Already tracking work somewhere else? `migrate-linear-tracking` brings a hand-rolled Linear setup, superpowers plans and specs, or `.scratch` ticket files into Linear, and writes nothing until you approve its manifest.

## Install

Install the plugin in each agent you use. Both need Linear access in the session: the Linear MCP server, or a Linear personal API key exported as `LINEAR_API_KEY` (or as the variable the repository's contract names on its `API key variable` line).

### Claude Code

```text
/plugin marketplace add buck-0x/bubblemech-spine
/plugin install bubblemech-spine@bubblemech-spine
```

To update, run `claude plugin marketplace update bubblemech-spine`, then `claude plugin update bubblemech-spine`.

The tracking pointer lives in `AGENTS.md`, which Claude Code loads natively from v2.1.277. A `CLAUDE.md` can shadow it: check with `/memory`, and see [Prerequisites](docs/guide.md#prerequisites) if it is missing.

### Codex

```bash
codex plugin marketplace add buck-0x/bubblemech-spine
codex plugin add bubblemech-spine@bubblemech-spine
```

Start a new task after installing. To pick up a new release, run `codex plugin marketplace upgrade bubblemech-spine`.

To install from a local checkout in either agent, use the checkout's path in place of `buck-0x/bubblemech-spine`.

## Quick start

In a repository you want to track:

| To | Claude Code | Codex |
|---|---|---|
| Start tracking in Linear | `/setup-linear-tracking` | `$bubblemech-spine:setup-linear-tracking` |
| Bring existing tracking into Linear | `/migrate-linear-tracking` | `$bubblemech-spine:migrate-linear-tracking` |
| Add a project spine | `/setup-spine` | `$bubblemech-spine:setup-spine` |
| Coordinate several sessions | `/coordinate-sessions` | `$bubblemech-spine:coordinate-sessions` |

Setup asks which Linear project the repository belongs to, whether you use `wayfinder`, whether some work only counts as done once it is deployed and accepted, which branches work is promoted through, and whether to install the status Action. Commit what it writes. Then start a new session and ask the agent to pick up an issue: it should move the issue to In Progress and name its branch after it.

## Skills

The skills are the same in both agents. Run one with `/<skill>` in Claude Code or `$bubblemech-spine:<skill>` in Codex.

**Used by the agent as work happens**

- **[linear-tracking](skills/linear-tracking/SKILL.md)**: applies the tracker contract when work starts, waits for you, resumes, or completes, including PR review feedback and release stages.
- **[orient-spine](skills/orient-spine/SKILL.md)**: prints a briefing of the spine plus open parent issues, wayfinder maps, and which In Progress issues have a live branch behind them; can sweep several repositories into one briefing. Writes nothing.
- **[amend-spine](skills/amend-spine/SKILL.md)**: the spine's only writer, run at spec approval, at plan retirement, or when you ask.

**Run when you ask**

- **[setup-linear-tracking](skills/setup-linear-tracking/SKILL.md)**: configures a repository: provisions Linear, writes the tracker contract and the `AGENTS.md` pointer.
- **[migrate-linear-tracking](skills/migrate-linear-tracking/SKILL.md)**: imports existing tracking into Linear, and upgrades a repository configured by an earlier release to the current contract.
- **[validate-linear-settings](skills/validate-linear-settings/SKILL.md)**: a read-only audit comparing the contract with live Linear and GitHub settings.
- **[setup-spine](skills/setup-spine/SKILL.md)**: interviews you and writes the project spine.
- **[coordinate-sessions](skills/coordinate-sessions/SKILL.md)**: coordinates several agent sessions on one repository: briefs a worker session per ready issue, checks each result against GitHub and Linear, and reports. Needs the repository to have opted in.

## What it changes

**In your repository**, only after you approve:

- `docs/agents/issue-tracker.md`, the tracker contract: the team, project, and conventions agents follow.
- `docs/agents/linear-graphql.md`, a generated copy of the plugin's GraphQL recipes, for sessions without the plugin. Keep repository rules in the contract: migration replaces a copy nobody edited.
- A tracking pointer in `AGENTS.md`.
- Optionally, the spine files (`docs/agents/spine.md`, `docs/agents/spine-log.md`, and an excerpt in `AGENTS.md`), the spine check and status Action under `.github/`, and a `linear-project.md` in any folder whose work belongs to another Linear project.
- If you opt in to session coordination, a `## Coordination` section in the tracker contract and the lease script, `scripts/agent-lease.sh` by default. Without the opt-in, it gains neither.

**In Linear**: a project if you ask for one, the missing labels (`agent` and the triage labels, plus wayfinder and `scope:release` labels when you use them), the Needs Human state and any release-stage states you approve, a spine link in the project description if you accept it, then the issues, comments, and retired-spec Documents your agents create.

Beyond those labels and states, it never changes Linear team settings or GitHub repository settings. When one needs changing, it tells you what to change.

## Principles

- **Linear holds the work; the repository holds the code and specs.** Issues link to commit-pinned permalinks; nothing is pasted in two places.
- **Re-read, don't remember.** People move issues too, so an agent re-reads an issue before acting on it.
- **Never blocked on Linear.** Without access, an agent keeps working, tracks in files, and leaves a `SYNC-TODO:` line to reconcile later.
- **Guidance, not enforcement.** Skills ask agents to follow the contract; nothing hooks into the agent. The only automation is opt-in and runs in your repository's GitHub Actions: the status Action on its schedule and the spine check on pull requests. Setup and migration write nothing you have not approved.

## Documentation

| Read | For |
|---|---|
| [docs/guide.md](docs/guide.md) | How it works in depth: the spine and its merge gate, completion scope, home repositories, migration, settings validation, session coordination, the status Action and its Linear OAuth app, and what is out of scope |
| [references/fundamentals.md](references/fundamentals.md) | The rules every skill follows |
| [docs/examples/](docs/examples/) | Example tracker contracts |
| [tests/README.md](tests/README.md) | Unit tests and the acceptance scenarios |
| [docs/specs/](docs/specs/), [docs/plans/](docs/plans/) | Design history; older files describe earlier releases |
| [CHANGELOG.md](CHANGELOG.md) | Release notes |

The mattpocock-skills binding was last checked against mattpocock-skills 1.3.2 plus unreleased changes on its `main` branch through 2026-11-27, and the superpowers integration against superpowers 7.0.2.

## Contributing

Bug reports and skills that led an agent astray are welcome as issues. Please open an issue before starting a larger change, and read [CONTRIBUTING.md](CONTRIBUTING.md) before opening a pull request. Report security problems privately as described in [SECURITY.md](SECURITY.md).

## License

The code and documentation are under the [MIT License](LICENSE). The BubbleMech name, logo, and artwork in `assets/` are not covered by that license.
