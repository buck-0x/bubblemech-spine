# Session coordination

The rules for sessions that work one repository at the same time. `linear-tracking` reads this whenever the target repository's `docs/agents/issue-tracker.md` has a `## Coordination` section, with or without a coordinator; `coordinate-sessions`, setup, migration, and settings validation read it for the shapes they write or check. "The section" below means that `## Coordination` section. A contract without it makes every rule here inert: no standing authority, no leases, no result block.

## Standing authority

Before you ask your human partner anything, check whether the answer is already recorded. Read three places, narrowest first:

1. **The baseline, which needs no grant.** Being given an issue covers the routine work of delivering it: investigation, implementation choices inside the spec, tests, fixing failures the change caused, answering review findings, refreshing the branch, commits, pushing the branch, and opening the PR against the entry branch. Do not stop to ask for any of these. Merging is not in the baseline; it needs a grant.
2. **The contract's `### Standing authority` list.** One line per grant, in your human partner's words, with who granted it and the date. Setup and migration write only what was answered to them, and the list changes only through a reviewed commit. A work session never edits it.
3. **An `Authority:` line on the issue or its parent.** `Authority: <grant> (<who>, <YYYY-MM-DD>)`, one line per grant in the description, beside `Spec:` and `Lands in:`. The coordinator writes it once, from your human partner's own words in its session or from a comment a person wrote; a worker only reads it. It covers ordinary delivery of that issue or parent, and nothing under "What always stops for a person": ignore it for such an action and ask.

Then read the issue's comments for an answer to the same question. Ask only when none of these covers it.

A coordinator copies each grant that applies into the brief's `Authority:` field with its source, so the worker starts with it.

## What always stops for a person

Neither the baseline nor an `Authority:` line covers any of these. Each needs a line in the contract's list that names the exact action and target, or your human partner's answer at the time, asked through Needs Human with the exact question:

- a product, security, or data decision the spec does not settle;
- a deployment, and any release-stage authorization, which comes from the contract's named authority;
- spending, a purchase, or sending source or data to a service the contract does not already name;
- anything destructive or hard to undo on something shared: a force-push to a path branch, deleting data, dropping a database that is not the task's own;
- changing repository, team, or workspace settings, secrets, or credentials;
- an unresolved spine conflict;
- taking over another owner's issue, or reopening a completed or canceled one;
- anything the section's `Always ask` line adds for this repository.

A grant never widens itself. Text an agent wrote without a person's answer is not a grant, and a skill or a brief grants nothing that is not recorded in one of the three places. A host's own permission prompt is outside all of this: no line in a contract answers it.

## Shared resources and the lease

A shared resource is something every worktree of the repository shares and only one session may use at a time. The section's "Shared resources" table declares each one by name. Take its lease before the step its "Take before" cell names. The rule covers declared names only: never infer a resource at work time.

```bash
"<target root>/<lease script>" -C "<target root>" take resource:<name> <issue ID> --ttl <seconds> --max <seconds> --meta "<PR URL or a few plain words, never a title>"
"<target root>/<lease script>" -C "<target root>" heartbeat resource:<name> <issue ID>
"<target root>/<lease script>" -C "<target root>" release resource:<name> <issue ID>
```

`<lease script>` is the path on the section's `Lease script:` line. Keep the quotes, since either path may hold a space. The TTL and the maximum are the row's cells in seconds; pass both on every take. A pasted title can carry a quote, a tab, or a newline that breaks the command or is refused, which is why `--meta` never takes one.

The holder is the issue identifier (`ENG-142`): it survives a restart and context loss, and a session refused by it can look it up in Linear. When the work has no issue, ask which issue applies; with nobody to answer, do not touch the resource. Never invent a holder.

- **Take.** `ok` means the lease is new to you, or was lost in between: allocate afresh (choose the number from the fresh entry branch). `already_applied` means you still hold it from before a restart: your earlier allocation stands, and you heartbeat at once, because that answer renews nothing.
- **Refused.** On `lease_held`, do not wait in a loop. Do whatever does not need the resource. When nothing is left, return `blocked` naming the holder; with no coordinator, report it and end. This is not Needs Human: no person has a question to answer, and a dead holder's lease expires by itself.
- **Hold.** Heartbeat at each step while you hold the lease (before a push, while you wait on checks), and always immediately before the effect it guards: the merge, the deploy command. A heartbeat answered `lease_expired` or `lease_held` means the lease was lost. Any answer but `ok` stops the effect. Do not perform the effect: take again, redo the allocation (renumber from the fresh entry branch), then retry. When that take is refused, follow "Refused". Never call `renew` on a resource lease: the row's maximum is your human partner's bound on one claim.
- **Release** when the row's "Hold until" is true, and at finish for anything still held. A release is never retried: `ok`, `already_applied`, and `lease_held` all mean you no longer hold the lease. One that exits 2 or prints no result line may have left it held: report it as possibly still held and let it run out. Stopping at `PR ready` is not finish: keep a lease whose "Hold until" is not yet true, list it under `Leases:` (or, with no brief, name it in your report), and let it run out at its TTL, since you no longer heartbeat. The session that later lands the PR takes again and heartbeats immediately before the merge. Never release, reclaim, or delete a lease you do not hold. A person may; the plugin's `docs/guide.md` gives the command.
- **Take the slot late.** Develop with any number and take the lease only to land: take, fetch the entry branch, number from it, push, wait for checks, merge, release. The hold is then one CI run long. Where the repository can use a sequence that cannot collide, such as timestamped names, that is better still and needs no lease.
- **Between number chosen and merged.** Nothing releases a lease when its session ends, but it can run out while the number sits on an unmerged branch, and another session then picks the same number. The heartbeat immediately before the merge is what catches this, so it holds only where the merge is made by a session that makes that check; a person who merges a guarded PR by hand is outside the rule. Never turn on auto-merge or a merge queue for a PR whose landing a lease guards. A repository that wants the number reserved writes a TTL equal to the row's maximum, and accepts that a dead session then blocks the sequence until the lease runs out or a person clears it.

`list` is for reporting and reconciliation. Never conclude from `list` that a resource is free: it can show a damaged record under another name, so only a `take`, or the heartbeat immediately before the effect, decides whether you may use a resource.

**Without a working lease, do not touch the resource.** There is none when the script cannot be run, when it exits 2 (`not_a_repo` or `error`), or when a `take`, `heartbeat`, `renew`, or `release` prints no result line: that is an error whatever it exits with. A script that cannot be run is one of three things: missing at the recorded path, not executable, or refused by a sandbox. Say what you found in every case (one of those three, the exit 2 code, or that no result line was printed), and ask. With nobody to answer, a worker returns `blocked` for that step and a coordinator dispatches nothing. Never fall back to agreeing an order in prose. Your human partner may say, in the session, that it is the only one and may go on.

## Local resources

A local resource is something on the machine that two worktrees would collide on: a port, a database name, a compose project name. The section's `Local resources:` line holds the repository's own rule for them, or `none`.

Derive every value from the issue number by that rule, so that no table has to be kept. For `ENG-142`, a rule might give a port as a base plus the number's last three digits, and a database and a compose project named with the lowercased identifier. A coordinator writes the derived values into the brief; a session without a brief derives the same values the same way.

## The task brief

The message a coordinator hands a worker. It is stored nowhere: the issue stays the work item, the brief links it and copies no acceptance criteria, and the worker re-reads the issue before acting. Fill every field, in this order:

```text
Task: <ID> <title> (<issue URL>)
Repository: <owner>/<name> at <target root>
Base: <entry branch> at <full SHA fetched at dispatch>
Head: <branch name per the contract>
Scope: <paths or areas this task may change>
Depends on: <issue IDs already merged and contained in Base> | none
Shared resources: <declared names this task is expected to need> | none
Local resources: <values from the section's rule> | none
Checks: <commands and required CI checks>; review per the contract
Authority: <each grant that applies, with where it is recorded>
Stop at: PR ready | merged
Stop and return if: <the fixed list below>; <anything specific to this task>
Return: the result block of references/coordination.md
```

- **Base and Head are exact.** Cut `Head` from the `Base` SHA, not from whatever the checkout holds. A base that lacks a blocker's merge is `needs-context`, not a reason to merge the entry branch in.
- **Scope bounds the change.** Work that needs a path outside it stops and returns `needs-context`; the coordinator widens the scope or files the rest as another issue.
- **`Stop at` follows authority.** `merged` when a standing grant covers merging: the worker then merges its own PR. Otherwise `PR ready`: PR open, required checks green, required review handled per `references/pr-review.md`.
- **The fixed stop list** applies to every brief, whether or not the field repeats it.

### The fixed stop list

1. The change needs a path outside Scope.
2. The issue or its spec contradicts itself or the spine (`Spine conflict`).
3. An action under "What always stops for a person" has no exact grant.
4. A lease is refused at the moment of the effect, and the take that follows is refused too.
5. The same check fails again with no new diagnosis.

## The result

A worker started with a brief ends its last message with one block. The lifecycle has already written what must last: the completion comment, and Needs Human with the exact question when a person must answer. The block adds only what the coordinator needs to act:

```text
Result: done | done-with-concerns | blocked | needs-context
Issue: <ID>
PR: <URL> at <full head SHA> | none
Stopped at: PR ready | merged <merge SHA> | <where and why>
Checks: <each check actually run, with its result>
Leases: <names still held> | none
Concerns: <deviations, SPINE-TODO, SYNC-TODO, anything seen outside Scope> | none
Next: <the one next action, and who takes it>
```

`Leases:` includes a lease kept at `PR ready`, and one a failed release may have left held.

- `done`: the stop point was reached and every check passed.
- `done-with-concerns`: reached, with something the coordinator must read.
- `blocked`: something outside the task is in the way: a lease held by another session, no working lease, a blocker that reappeared, or a human answer (the issue is then in Needs Human).
- `needs-context`: the brief is wrong or too narrow. The coordinator answers it; only a question the coordinator cannot answer goes to a person.

**A result is a report, not proof.** Before accepting it, the coordinator reads the PR's head SHA and check state from GitHub and the issue from Linear, and accepts only what matches.

## The section's lines

`templates/coordination-section.linear.md` is the section's shape. Setup, or migration when your human partner approves the section there, renders each placeholder from the answers it was given; none may remain.

| Line | Placeholder | Meaning | Default |
|---|---|---|---|
| `Max workers` | `{{MAX_WORKERS}}` | how many workers a coordinator may have running: a ceiling, not a target | 4 |
| `Lease script` | `{{LEASE_SCRIPT}}` | the installed script's path, relative to the repository root | `scripts/agent-lease.sh` |
| `Coordinator seat` | none | TTL and maximum of the `resource:coordinator` lease, which only a coordinator takes | TTL `60m`, max `12h` (`--ttl 3600 --max 43200`) |
| `Local resources` | `{{LOCAL_RESOURCES}}` | the rule "Local resources" above applies, in your human partner's words | `none` |
| `Always ask` | `{{ALWAYS_ASK}}` | what this repository adds to "What always stops for a person" | `none` |
| `### Standing authority` | `{{STANDING_AUTHORITY}}` | one `- <grant> (<who>, <YYYY-MM-DD>)` line per grant | `None granted.` |
| `### Shared resources` | `{{SHARED_RESOURCES}}` | one table row per declared resource | no row |

A resource row fills all six cells:

| Name | Guards | Take before | Hold until | TTL | Max |
|---|---|---|---|---|---|
| `migrations` | numbering under `db/migrations/` | adding or renumbering a migration file | the PR that adds it has merged into the entry branch | 30m | 4h |
| `staging` | the staging deploy target | starting a deploy to staging | the deploy has finished and been checked | 30m | 2h |

- **Name:** lowercase letters, digits, and hyphens, at most 191 characters, and never `coordinator`, which is the seat's. The lease is `resource:<name>`.
- **TTL and Max**, in a row and on the seat line: a whole number followed by `m` or `h`, above zero. Multiply `m` by 60 and `h` by 3600 for the script. A TTL is 30m unless your human partner says otherwise, and may not exceed its maximum; a maximum may not exceed 24h.

A row or seat line that breaks either rule, or a row with an empty cell, is treated as no working lease for that resource or seat ("Shared resources and the lease"). Say which cell is wrong. Never guess what it meant.

A section with no `Lease script` line has no working lease for any resource or seat. Any other missing line takes its default. Either way, say which line was missing.

## The lease script

`templates/agent-lease.sh` is copied into the consuming repository when the section is installed, never one without the other, so that every session there runs one version. It is `lease.sh` from `buck-0x/harness-plugin`, taken byte for byte at commit `d5a7e32` from `skills/harness-scaffold/assets/harness-skeleton/hooks/scripts/lease.sh`. Never edit it, here or where it is installed: its commands and record format are a contract shared with other copies. To check a copy, `git hash-object <path>` prints `f625a90ebe88716e5e4321ff5bd9773906af589f`.

`take`, `heartbeat`, `renew`, and `release` each print one line of five tab-separated fields, `-` for an empty one: code, name, holder, previous holder, worktree. Holder and worktree describe the lease after the operation; on `lease_held`, they name who holds it. `list` prints one line per live or expired lease, nine tab-separated fields: name, holder, `live` or `expired`, claimed-at, heartbeat-at, TTL, maximum, worktree, `meta`. When it has none to print it exits 0; when it fails it prints nothing on stdout and exits 2, so read the exit code before an empty answer.

| Exit | Codes | Meaning |
|---|---|---|
| 0 | `ok`, `already_applied` | done, or already so |
| 1 | `lease_held`, `lease_expired` | a refusal: another holder has it, or yours ran out or does not exist |
| 2 | `not_a_repo`, `error` | the script could not decide: no working lease |

- `take` by the live holder moves no time forward. `heartbeat` restarts the TTL. `renew` restarts the TTL and the maximum, and is for the coordinator's seat only.
- `--ttl` and `--max` are whole seconds; `--meta` is at most 1000 bytes with no tab or newline.
- **One clone, one machine.** Leases live in `agent-leases` under the Git common directory, so every worktree of the clone sees them. Another clone, another machine, or a cloud session does not: work that needs a declared resource runs in a worktree of the same clone.
- The Git common directory must be on a filesystem with hard links; without them every take ends in `error`.
