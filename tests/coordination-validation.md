# Session coordination: validation record

This file records the checks behind `docs/specs/2026-12-11-session-coordination-design.md`. It covers the "Open before building" items and the acceptance scenarios 45 to 55 of `tests/README.md` (steps and tags in `tests/coordination-scenarios.md`).

**No agent session has run any of the new or changed skills (setup step 5f, migration's coordination items, `coordinate-sessions`, validation's rows) end to end.** No check here used a live Linear project, GitHub, or a second agent session.

Words used below:

- `passed`: the whole check was run and gave the expected result.
- `partly run`: the row says which part ran; the rest is not verified.
- `simulated`: the session that wrote this record carried out some of a scenario's steps by hand in scratch repositories, following the shipped skill text. It shows what those commands do, not that a session takes them; this is weaker than the `simulated` tag of `tests/coordination-scenarios.md`, an agent session with supplied Linear and GitHub responses.
- `not run`: nothing of the check was run. A precondition observed on the way is named and counts for nothing.

The scenarios not run, except 55, need someone with a scratch Linear project, GitHub access, and two agent sessions. Scenario 55 needs harness-plugin's leases installed in a scratch clone and a session of each plugin, not Linear or GitHub. The Codex rows also need a Codex session, and a row that needs more says so.

Environment of every check run here, on 2026-12-26: Claude Code 2.1.357 on macOS, in a linked git worktree; `/bin/bash` 3.2.57; Python 3.12.10; git 2.56.1.

## Open before building

| Item | Date | Agent | What was run | Result |
|---|---|---|---|---|
| 1. The lease script meets the interface table | 2026-12-26 | Claude Code 2.1.357 | `python3 -m unittest tests.test_agent_lease -v` on macOS, bash 3.2.57, Python 3.12.10, against blob `f625a90` | `partly run`: 21 tests, 20 ok, 1 expected failure, so the script fails one case (`list`, the known gap below). The raced `release` is left to upstream's selftest, not run here |
| 1. The same file on Ubuntu, and on Python 3.10 and 3.13 | | | nothing | `not run`. CI runs it on Ubuntu with both Python versions once the branch has a pull request; nothing has been pushed |
| 2. Sandboxed writes, Claude Code | 2026-12-26 | Claude Code 2.1.357 | the same test file, started from a linked worktree. It takes leases from linked worktrees of temporary repositories, not of this clone | `not run` for the sandbox claim: the commands ran with no macOS sandbox on them (`sandbox-exec` could apply a profile, which it cannot inside one). Needs a Claude Code session with the sandbox on |
| 2. Sandboxed writes, Codex | | | nothing | `not run`. Needs a Codex session with the workspace-write sandbox |
| 2. A filesystem without hard links | | | nothing | `not run`. Needs such a filesystem |
| 3. Codex worktrees share the clone | | | nothing | `not run`. Needs the Codex app |
| 4. Starting a worker, Claude Code | 2026-12-26 | Claude Code 2.1.357 | observed while building this branch, not as a test of the skill: the Agent tool started subagents that worked in the same worktree and returned their last message to the starting session | `partly run`. A worker in its own worktree was not exercised, and no other mechanism was tried |
| 4. Starting a worker, Codex | | | nothing | `not run`. Needs a Codex session |
| 5. The upstream gate | | | nothing | `not run`. Needs a scratch repository with both plugins installed, harness-plugin at main commit `8c62f76` (plugin 0.8.0, its pull request 5 merged), and a session of this plugin taking a `resource:` lease |
| 6. Git leaves the directory alone | 2026-12-26 | Claude Code 2.1.357 | `test_git_housekeeping_leaves_the_directory`: a lease taken, then `git gc --prune=now` and `git worktree prune` | `passed` on macOS with git 2.56.1 |

### Known gap in the pinned lease script

On a record that names another lease, `list` of the pinned script (blob `f625a90`) prints the record under the name it carries and exits 0, where the spec's "Lease interface" says that is `error`. `test_list_refuses_a_record_that_names_another_lease` pins it, marked as an expected failure, and the spec's "Deviations" lists it. Every operation that grants or guards an effect fails closed.

## Scenarios

Unit tests named by a scenario ran in the full suite (see "Release checks"). They check wording or the script, so they pass no scenario here.

| Scenario | Date | What was run by hand | Result |
|---|---|---|---|
| 45. Setup with coordination | 2026-12-26 | In a scratch repository: the contract template with stand-in values, the section template rendered, then setup step 6's install commands, `git add`, and commit | `simulated`, the file steps of the yes answer only. Seen: no `{{` and no marker left; the script executable, mode 100755, blob `f625a90`, byte-identical to the plugin's copy, committed with the contract. Not exercised: the questions of step 5f, the Linear provisioning, and the second repository answering no; they need a setup session and Linear |
| 46. Two coordinators | | nothing | `not run`. Needs two agent sessions and a Linear project |
| 47. Dispatch | | nothing | `not run`. Needs Linear and worker sessions |
| 48. Results | | nothing | `not run`. Every step needs GitHub, Linear, and a worker session |
| 49. Standing authority | | nothing | `not run`. Needs Linear, GitHub, and worker sessions |
| 50. A leased sequence | | nothing | `not run`. Needs two worker sessions, Linear, and GitHub |
| 51. A session nobody dispatched | 2026-12-26 | In the scratch repository of 45: `take resource:migrations ENG-142` from a linked worktree, a second `take` as `ENG-143`, a migration file committed, `heartbeat`, a local merge standing in for the PR, `release`, `list` | `simulated`, the lease commands only. Seen: `ok`; `lease_held` naming `ENG-142`; `ok`; `ok`; an empty list at exit 0. Not exercised: an ordinary session choosing to take the lease, the issue, and the PR; they need an agent session, Linear, and GitHub |
| 52. Local resources | | nothing | `not run`. Needs a coordinator and two worker sessions |
| 53. An existing repository | 2026-12-26 | In a scratch repository with a contract rendered from the `origin/main` template (plugin 0.14.0) and a hand-written `coordinate-work` skill: `contract_upgrade.py diff`, `apply` of the one item, `diff` again, the retrofit reference's two `git ls-files` commands, then the section and script installed by hand and `diff` once more | `simulated`, the script and command steps only. Seen: `diff` proposed the marker and nothing else; after `apply`, and again after the section was installed, it proposed nothing; `ls-files` listed the hand-written skill. Not exercised: a session working an issue, `coordinate-sessions` stopping, and either migration run with its manifest and gate; they need agent sessions and Linear |
| 54. Lease unavailable | | precondition only: with the execute bit removed, running the script gave `Permission denied` (exit 126 from `sh`) and no result line | `not run`. What an attended session, a worker, and a coordinator then do needs those sessions and Linear |
| 55. Both plugins in one clone | | nothing | `not run`. Needs harness-plugin's leases installed in a scratch clone and a session of each plugin |

## Release checks, 2026-12-26

Run in the linked worktree against `origin/main`, the base the branch was cut from.

- `python3 -m unittest discover -s tests`: 1060 tests, OK, 1 expected failure (the known gap above).
- `git diff --check origin/main...HEAD`: no output, exit 0.
- The four manifests (`.claude-plugin/plugin.json`, `.claude-plugin/marketplace.json`, `.codex-plugin/plugin.json`, `.agents/plugins/marketplace.json`) parsed. Both plugin manifests and both version fields of `.claude-plugin/marketplace.json` read `0.16.0`; `.agents/plugins/marketplace.json` has no version field.
- The packaging check of `tests/README.md` (a new task in each agent offering every skill, explicit invocation in both): `not run`. Needs an install in Codex and in Claude Code.
