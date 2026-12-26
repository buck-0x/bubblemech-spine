# Session Coordination

**Date:** 2026-12-11
**Status:** Implemented in release 0.16.0; live acceptance pending, and `tests/coordination-validation.md` records what was and was not run. Approved by your human partner on 2026-12-23; the rest of this header and the text below were written before the build. Three choices marked "(agreed)" were settled with your human partner on 2026-12-11, before this draft. Questions 1 to 8 were settled on 2026-12-23, each at the answer already written into the decisions ("Settled questions"). That answer first reached this spec by relay from another session; your human partner then confirmed it in the session that wrote this spec, and with it the approval. At approval the implementation had not started and waited for your human partner to say build. The design depends on a lease script that merged to harness-plugin's main branch on 2026-12-23 (PR 4 there, merge commit `d5a7e32`), with the defects found in review fixed; this plugin had then neither copied nor run it ("Lease interface" and "Open before building").

This spec adds one skill, `coordinate-sessions`, and one contract section, `## Coordination`, so that several agent sessions can work one repository at the same time without colliding. It reuses the tracker contract, Needs Human, and orientation; it adds no Linear state, label, or record type, and no hook.

## Problem

**Nothing in the plugin decides who works what when many sessions run at once.** `linear-tracking` guards one case: two sessions taking the same issue, by assignment. Its own text says assignment "is not proof another agent session is idle". Sessions in separate worktrees still pick overlapping work, cut branches from stale bases, and grow large PRs that conflict at merge.

**A session stops for approvals it already has.** An approval given once (merge when checks pass, send the source to the configured reviewer, carry on through the tickets of an approved spec) lives in a chat that the next session never sees. Each worker asks again, and each question costs a human turn.

**Things that are shared across worktrees have no owner.** The next number in a migration sequence, a deploy target, one emulator: two branches take the same slot and find out at merge. A sentence that says "serialize these" is followed until load rises.

**Worktrees share one machine.** Two sessions start a dev server on the same port or reset the same local database.

A consuming project hand-wrote a coordinator on top of this plugin to solve these. Most of what it wrote is specific to that project; the next section says which parts its history supports.

## What this was checked against

One private consuming project (not named here) ran up to 20 sessions a day in separate worktrees and wrote its own coordinator skill, launch contract, recovery reference, run schema, and validator. Its history from September to December 2026 (770 PRs, 2,687 CI runs) was read on 2026-12-11. It is one project and the figures are correlation, not a controlled comparison.

| Period | What changed | PRs merged a week | PRs open over 24h | Lines per PR |
|---|---|---|---|---|
| 21 Sep to 1 Oct | Up to 20 sessions a day, no coordinator | 39 to 54 | 15 in the worst week | 1,500 to 2,700 |
| From 13 Oct | One dispatcher and a bounded task contract | 69 to 88 | 0 | 700 to 950 |
| From 26 to 28 Oct | "Continue authorized work automatically" and standing review authority | 101, then 231 | 0 | as above |

- Merges of the main branch into a feature branch ran at 0.5 to 0.9 per PR before the dispatcher.
- In the peak week there was about one human turn per merged PR.
- Isolation in CI mattered (superseded runs canceled, ports and database names per task). CI speed did not: successful runs got slower, from 3 to 13 minutes, while throughput rose.
- No effect could be measured from the heavier machinery: lease epochs, retry-authority records, approval-evidence records. The run validator took eight fixes in two days and was then barely touched. The project's own skill says of its epoch that it is "a recorded generation, not an atomic lock".
- One problem stayed: shared sequences. Commits that renumber a migration peaked in the busiest week (about 12 on one day) although prose told sessions to serialize them.

So five things are worth generalizing: one dispatcher, a bounded task contract with an exact base and head and a fixed result, standing authority, local resources allocated per task, and a real lease on named shared resources.

## Terms

- **Coordinator:** a session running `coordinate-sessions`. It selects issues, briefs workers, checks what they return, and reports. It writes no code.
- **Worker:** an ordinary `linear-tracking` session that was started with a task brief. It works one issue on one branch.
- **Seat:** the one coordinator place per clone, held as a lease.
- **Task brief:** the message a coordinator hands a worker. It is the bounded task contract.
- **Standing authority:** approvals recorded where the next session will read them, so that it does not ask again.
- **Shared resource:** something every worktree of the repository shares and only one session may use at a time, declared by name in the contract.
- **Lease:** an exclusive, expiring hold on a name, taken through the lease script.
- **Local resource:** something on the machine that two worktrees would collide on: a port, a database name, a compose project name.

## Decisions

Scope and placement:

1. **The coordinator is a skill in this plugin, and nothing is shared with harness-plugin but one lease script (agreed).** harness-plugin builds the script and enforces leases for its own machine loop with hooks; this plugin copies the script unchanged. There is no third plugin and no shared runtime.
2. **Three layers, and only the top one is the coordinator.**
    - Contract rules: standing authority, shared resources, and local resources live in a `## Coordination` section of `docs/agents/issue-tracker.md` and in the plugin's `references/coordination.md`. Every session applies them through `linear-tracking`, with or without a coordinator, because a session nobody dispatched collides on a migration number like any other.
    - Worker: a `linear-tracking` session with a brief. There is no worker skill.
    - Coordinator: `coordinate-sessions`, run only when your human partner asks (`disable-model-invocation: true` in Claude Code, `allow_implicit_invocation: false` in Codex). It starts sessions and spends tokens, so it is never started by inference.
3. **Opt-in per repository.** The section's presence turns the rules on. A contract without it behaves exactly as today: no standing authority, no leases, and `coordinate-sessions` stops with "No Coordination section in this repository's contract; run migrate-linear-tracking to add one."
4. **One target repository per run.** The coordinator resolves its target by `references/target-repo.md`, "Each skill's opening step", and dispatches only issues that land there: no `Lands in:` line, or one naming the target. A ticket that lands elsewhere is listed in the report and left alone.
5. **The skill names no host tool.** A worker is started the way the host offers (a subagent or a new session in Claude Code, a new thread or `codex exec` in Codex), each in its own worktree under the repository's worktree rules. Where the host offers nothing, the coordinator prints the brief and your human partner starts the worker. Correctness never rests on the mechanism: every fact the coordinator needs afterwards is read from Linear, Git, and the lease list.

The single dispatcher:

6. **The seat is a lease named `resource:coordinator`.** The coordinator takes it before anything else, heartbeats it before every dispatch, and renews it at every pass over results; `renew` restarts the hard maximum in the same step, so a live coordinator does not lose the seat to its maximum. Defaults: TTL 60 minutes from the last heartbeat, hard maximum 12 hours; both are lines in the section.
    - **Two coordinators start.** The second take is refused `lease_held`. That session prints the holder and its worktree, prints the orientation briefing, dispatches nothing, and stops. It never waits in a loop and never reclaims a live seat.
    - **The seat expired.** A take on an expired lease succeeds and names the previous holder. The new coordinator then reconciles before its first dispatch: everything orientation lists as In Progress or Needs Human, every branch that carries an issue identifier, and every live lease is in flight and is not dispatched again.
    - **The old coordinator is still alive.** Its next heartbeat or renew is refused. `lease_held` means another coordinator has the seat: it stands down, dispatches nothing more, and reports what it had in flight. `lease_expired` means the seat ran out with nobody on it (a full TTL without a heartbeat, or a full maximum without a pass over results): it tries one take, carries on after a reconcile pass when that succeeds, and stands down when that is refused.
    - **Holder id.** `coordinator:<token>`, where the token is the host's session id when the host exposes one and otherwise eight random hex characters chosen at start and stated in the announce line. A coordinator that lost its token after context loss may adopt the id `list` shows for its own worktree only on your human partner's yes; unattended, it waits for expiry.
    - **Limit.** A lease is seen by every worktree of one clone on one machine, whichever agent made the worktree. A coordinator in another clone, on another machine, or in a cloud session is not seen. Orientation's claim check still shows its workers' claims, which is today's guard and no worse.
7. **What the coordinator does, as one loop with no modes.**
    1. Resolve the target, read the contract and its Coordination section, take the seat.
    2. Derive the work map and the claim check as `orient-spine` sections 2 and 3 do; with a spine, run `orient-spine` for the target instead of repeating them. Run the lease script's `list`.
    3. Take the run's scope from your human partner: a parent issue, a list of issues, or "everything ready in the project". When someone is there, show the first batch and wait for a yes; the scope is itself a grant (decision 12).
    4. An issue is dispatchable when it is open, on the contract's team, carries the role label the contract maps to `ready-for-agent`, is implementation scope, lands in the target, is unblocked by the contract's blocker rules, and is not in flight by step 2. Release-stage work is never dispatched: its evidence names people.
    5. For each dispatchable issue, up to the section's `Max workers` (default 4; a ceiling, not a target): fetch the entry branch, write the brief (decision 9), heartbeat the seat, start the worker.
    6. For each result (decision 10): check it against GitHub and Linear before accepting it, then accept, answer, brief again, or report.
    7. Repeat until nothing is dispatchable and nothing is in flight. Report, then release the seat.
8. **What the coordinator never does.** It does not edit a worker's branch, set a status on a worker's issue (the worker's lifecycle does), answer a Needs Human question for a person, grant or widen authority, reclaim a live lease, or take over an issue it did not start: `linear-tracking`'s ownership guard applies to it as to any session. A worker it started itself in this run that ended without a result may be briefed again on the same branch, to resume from the branch's head. A question on one issue blocks that issue's dependents only; the coordinator keeps dispatching independent work.

The task brief and the result:

9. **The brief is a message with fixed fields, and it is stored nowhere.** The issue stays the work item: the brief links it and copies no acceptance criteria, because a worker re-reads the issue before acting. A coordinator that takes over rebuilds any brief from the issue and the branch.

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

    - **Base and Head are exact.** The worker cuts `Head` from the `Base` SHA, not from whatever its checkout holds. A base that lacks a blocker's merge is `needs-context`, not a reason to merge the entry branch in.
    - **Scope bounds the change.** Work that needs a path outside it stops and returns `needs-context`; the coordinator widens the scope or files the rest as another issue.
    - **`Stop at` follows authority.** `merged` when a standing grant covers merging; otherwise `PR ready`: PR open, required checks green, required review handled per `references/pr-review.md`.
    - **The fixed stop list:** the change needs a path outside Scope; the issue or its spec contradicts itself or the spine (`Spine conflict`, as today); an action on the always-ask list with no exact grant; a lease refused at the moment of the effect (decision 14); the same check failing again with no new diagnosis.
10. **The result is one block at the end of the worker's last message.** What must last is already written by the lifecycle: the completion comment (what changed, verification, SHAs) and, for a human question, Needs Human with the exact question. The block adds only what the coordinator needs to act.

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

    - `done`: the stop point was reached and every check passed.
    - `done-with-concerns`: reached, with something the coordinator must read.
    - `blocked`: something outside the task is in the way: a lease held by another session, a blocker that reappeared, or a human answer (the issue is then in Needs Human).
    - `needs-context`: the brief is wrong or too narrow. The coordinator answers it; only a question the coordinator cannot answer goes to a person.
    - **A result is a report, not proof.** Before accepting it the coordinator reads the PR's head SHA and check state from GitHub and the issue from Linear, and accepts only what matches.
11. **The worker merges its own PR when a standing grant covers merging.** The session that holds a lease is the one that lands the change, a coordinator that dies strands no approved PR, and `linear-tracking`'s finish boundary (status repair, parent checks, retirement) runs unchanged in the session it was written for. Order between PRs comes from `blocks` edges: a blocked issue is not dispatched until its blocker has merged. Without the grant the worker stops at `PR ready` and the coordinator's report lists the PRs awaiting merge. The consuming project had its coordinator merge; this is settled question 1.

Standing authority:

12. **Authority is read from three places, narrowest first, before any question is asked.** The rule applies to every session in a repository whose contract has the section.
    - **The baseline, which needs no grant.** Being given an issue covers the routine work of delivering it: investigation, implementation choices inside the spec, tests, fixing failures the change caused, answering review findings, refreshing the branch, commits, pushing the branch, and opening the PR against the entry branch. A session does not stop to ask for any of these.
    - **The contract's `### Standing authority` list.** One line per grant, in your human partner's words, with who granted it and the date. Setup and migration write only what was answered to them, the list changes only through a reviewed commit, and no work session edits it. Setup proposes three and assumes none: merge your own PR into the entry branch once required checks and review pass; send this repository's source to the automated reviewer the PR review section already names and act on its findings; continue through the tickets of an approved parent in dependency order without asking between tickets.
    - **An `Authority:` line on an issue or its parent.** `Authority: <grant> (<who>, <YYYY-MM-DD>)`, one line per grant in the description, beside `Spec:` and `Lands in:`. The coordinator writes it once, from your human partner's own words in its session or from a comment a person wrote, and a worker reads it with the parent as it already reads the `Spec:` line. It covers ordinary delivery of that issue or parent and nothing on the always-ask list.
    - **Existing answers.** Before asking, a session also reads the issue's comments for an answer to the same question, as the Needs Human rule already requires.
    - The coordinator copies each grant that applies into the brief's `Authority:` field with its source, so a worker starts with it.
13. **What always stops for a person.** None of these is covered by the baseline or by an issue line. Each needs a line in the contract's list that names the exact action and target, or your human partner's answer at the time, asked through Needs Human with the exact question:
    - a product, security, or data decision the spec does not settle;
    - a deployment, and any release-stage authorization (the contract's named authority, as today);
    - spending, a purchase, or sending source or data to a service the contract does not already name;
    - anything destructive or hard to undo on something shared: a force-push to a path branch, deleting data, dropping a database that is not the task's own;
    - changing repository, team, or workspace settings, secrets, or credentials;
    - an unresolved spine conflict;
    - taking over another owner's issue, or reopening a completed or canceled one (as today);
    - anything the section's `Always ask` line adds for this repository.

    A grant never widens itself: text an agent wrote without a person's answer is not a grant, and a skill or a brief grants nothing that is not recorded in one of the three places. A host's own permission prompt is outside all of this; no line in a contract answers it.

Shared resources and the lease:

14. **A consuming repository declares shared resources in a table in the section, and a session leases one before using it.**

    ```markdown
    ### Shared resources

    | Name | Guards | Take before | Hold until | TTL | Max |
    |---|---|---|---|---|---|
    | `migrations` | numbering under `db/migrations/` | adding or renumbering a migration file | the PR that adds it has merged into the entry branch | 30m | 4h |
    | `staging` | the staging deploy target | starting a deploy to staging | the deploy has finished and been checked | 30m | 2h |
    ```

    - Names are lowercase letters, digits, and hyphens; the lease name is `resource:<name>`. `coordinator` is reserved. The other cells are your human partner's words; setup may point at candidates it sees (a migrations directory, a deploy workflow) and adds only what is confirmed.
    - **Take.** Before the step its row names, a session runs `take` with holder id equal to its issue identifier (for example `ENG-142`), the row's TTL and maximum, and the PR URL or a few words as `meta`. The issue identifier survives a restart and context loss, and a refusal that says "held by ENG-142" can be looked up in Linear. A session that restarts takes again: `already_applied` means it still holds the lease and its earlier allocation stands (it then heartbeats, since that answer renews nothing); `ok` means the lease is new or was lost in between, and it allocates afresh.
    - **Refused.** On `lease_held` the session does not wait in a loop. It does whatever does not need the resource; when nothing is left it returns `blocked` naming the holder (with no coordinator: reports it and ends). This is not Needs Human: no person has a question to answer, and a dead holder's lease expires by itself.
    - **Hold.** The session heartbeats at each step while it holds the lease (before a push, while it waits on checks) and always immediately before the effect the lease guards: the merge, the deploy command. A refused heartbeat means the lease was lost: the effect is not performed, the session takes again and redoes the allocation (renumbers from the fresh entry branch) before it retries; when that take is refused, the rule above applies. This check is the whole fence; there are no epochs. A session does not call `renew` on a resource lease: the row's maximum is your human partner's bound on one claim.
    - **Release** when the row's "Hold until" is true, and at finish for anything still held. A session never releases, reclaims, or deletes a lease it does not hold. A person may: `docs/guide.md` gives the command.
    - **Take the slot late.** The reference recommends developing with any number and taking the lease only to land: take, fetch the entry branch, number from it, push, wait for checks, merge, release. The hold is then one CI run long. It also says the better fix where the repository can make it: a sequence that cannot collide (timestamped names) needs no lease.
    - **Between number chosen and merged.** A lease here is held under the issue identifier, not by a session, and nothing releases it when a session ends. It can still run out, by its TTL or its maximum, while the number sits on an unmerged branch; another session then takes the lease, reads the entry branch, and picks the same number. That collision is caught before it lands, not prevented: the session whose lease ran out has its heartbeat refused before its merge, takes again, and renumbers from the entry branch as it then stands. This holds only where the merge is made by a session that makes the check. So a session never turns on auto-merge or a merge queue for a PR whose landing a lease guards, and a person who merges one by hand is outside the rule, as everywhere in this plugin. A repository that wants the number reserved writes a TTL equal to the row's maximum (24 hours at most) and accepts that a dead session then blocks the sequence until the lease runs out or a person clears it. Upstream's `hold: merge` reserves the same way, with a 24-hour lease under the item's id that its ledger script keeps alive ("Lease interface", item 9); this plugin has no script that would keep one alive, so a reservation here ends at the row's maximum.
    - **A resource nobody declared has no lease.** The rule covers declared names only, and nothing is inferred at work time.
15. **The lease script is installed in the consuming repository, with the section or not at all.** Setup copies the plugin's `templates/agent-lease.sh` (upstream's `lease.sh`, byte for byte, under this plugin's file name) to `scripts/agent-lease.sh` or the path your human partner gives, and the section's `Lease script:` line records the path. Installed there, every session in the repository runs one version, and the repository's own tooling can call it (a `make migration` target that takes the lease is enforcement by structure, which no skill can give). Migration compares the installed copy with the plugin's and proposes a replacement when they differ, as it does for `status_action.py`.
16. **Without a working lease, a session does not touch the resource.** The script missing, not executable, refused by a sandbox, or `not_a_repo` (any exit 2 from the script): the session says which, and asks. With nobody to answer, a worker returns `blocked` for that step and a coordinator dispatches nothing. Prose serialization is what failed in the evidence, so there is no silent fallback to it. Your human partner may say, in the session, that it is the only one and may go on (settled question 3).

Local resources:

17. **Local resources are a rule written in the section, not machinery.** The section's `Local resources:` line holds the repository's own rule in your human partner's words, or `none`. Setup asks what collides between worktrees and suggests deriving every value from the issue number, so that no table has to be kept: a port as a base plus the number's last three digits, a database and a compose project named with the lowercased identifier. The coordinator writes the derived values into each brief; a session without a brief derives them the same way. `docs/guide.md` adds the two CI practices the evidence supports, as advice the plugin installs nothing for: cancel superseded runs per PR, and name databases and ports per run.

## Lease interface

The script is an external dependency: harness-plugin's `docs/spec-agent-coordination.md`, revision 3 of 2026-12-11 (approved at commit `d8ca47a`) as amended through commit `0391d6b` of 2026-12-16, sections "Lease record", "Lease script interface", and "Item lifecycle across worktrees". The first draft of this spec was written against revision 2 and listed eight mismatches. Revision 3 answers them and fixes the interface as a contract that is the same in every copy of the script; an amendment to it answers the two items this spec raised next (9 and 10 below). Revision 3's Status line records its owner's approval on 2026-12-11, so everything below marked "settled" is settled. The script is built: `skills/harness-scaffold/assets/harness-skeleton/hooks/scripts/lease.sh` in harness-plugin, first at commit `66966c1`, on a branch that merged on 2026-12-23. It is not copied into this plugin, and this plugin has run nothing against it.

**State of the script on 2026-12-23.** harness-plugin PR 4 merged on 2026-12-23 as merge commit `d5a7e32` on its main branch; the PR ahead of it there (PR 3) merged the same day. The script last changed at `217c7a2` and is the same file, git blob `f625a90`, at `0391d6b`, at the PR's tip `52d94ba`, and on main at `d5a7e32`, where it sits at `skills/harness-scaffold/assets/harness-skeleton/hooks/scripts/lease.sh` (the blob ids were compared for this section; main was read after the merge). The fail-open defects found in review are fixed in it. Nothing is copied yet: the copy is taken by blob id, and the commit it was taken from is recorded with it. A draft PR upstream (PR 5, the role check) moves the file below `harness/` without changing it; the blob is the same at that PR's tip `0d3ba99`.

How it got there, in short; upstream's spec records every item under "Review fixes, 2026-12-14" (item 15) and its four "Lease script fixes" sections (items 17 to 36):

- `66966c1`, the first build: with `GIT_DIR` or `CDPATH` set in the caller's environment, three holders each got `ok` on one live name. Six smaller defects were reported beside it.
- `acf29db`: one added line clears those variables.
- `cadc5ac`: the six fixed, among them names that differ only in case, which are now separate leases. One of its fixes let a second holder take a live lease when `date` failed, and with `SHELLOPTS=noglob` inherited a live lease read as no lease.
- `119ec34`, `97c9f5b`, `217c7a2`: three more rounds, each answering an independent review of the commit before it. They closed the unreadable clock, inherited shell options, exported shell functions, a record believed under a stale number, names that were not encoded as expected, and signals.

What is established about the tip, and by whom:

- **Run by the relaying session** on `0391d6b` under `/bin/bash` 3.2, not here: upstream's selftest, 1002 passed and none failed; a failing `date` is `error` with nothing granted; an exported `date` function, an inherited `SHELLOPTS=noglob`, `GIT_DIR`, and `CDPATH` each leave a second holder refused `lease_held`; names differing only in case are two leases; renew by the holder is `ok` and release by another holder is `lease_held`; in 20 of 20 rounds of ten concurrent takes exactly one got `ok`.
- **Upstream's own claim, re-run by nobody this spec can cite:** the selftest's lease section fails on all 59 of the first reviewer's single-line breaks of the script and on 68 of upstream's own; five lines have no case that fails without them.
- **Not independently read:** the last lease commit, `217c7a2`. Upstream says so itself.
- **Read here:** the contract sections at the tip. Nothing was run here.

The contract's operations, arguments, result line, codes, exit codes, `format=1`, directory name, and 24-hour ceiling did not change through any of this. What the fixes added or tightened is in the table and the bullets below. `tests/test_agent_lease.py` ("Testing") covers what a caller can see on its own account and does not rely on upstream's selftest.

```
lease.sh [-C <path>] take      <name> <holder> [--ttl <seconds>] [--max <seconds>] [--meta <string>]
lease.sh [-C <path>] heartbeat <name> <holder>
lease.sh [-C <path>] renew     <name> <holder>
lease.sh [-C <path>] release   <name> <holder>
lease.sh [-C <path>] list
```

| Need | Revision 3, as amended through `0391d6b` |
|---|---|
| `take <name> <holder>` with a TTL, a hard maximum, and an optional `meta` | `ok`, exit 0, on a lease that is free, released, or expired; over an expired one the result line names the previous holder. `lease_held`, exit 1, with the holder and its worktree, while another holder's lease is live. `already_applied`, exit 0, when the caller already holds it live: nothing is written and the lease is not renewed. |
| `heartbeat <name> <holder>` | `ok` only while the caller is the live holder. `lease_expired`, exit 1, when the caller's lease expired, passed its maximum, or does not exist; `lease_held`, exit 1, when another holder has it, live or expired. It never revives a lease. |
| `renew <name> <holder>` (added upstream at `d7634e3`) | For the live holder only: restarts the maximum and the TTL in one publish, so the lease is never free while it is renewed. It takes no options and keeps the TTL, maximum, worktree, and `meta` of the take. Refused as `heartbeat` is. The maximum then bounds the time between renewals; a caller that wants it to bound the whole claim never calls `renew`. |
| `release <name> <holder>` | `ok` when the caller held it, live or expired, as the call began. That stays `ok` when another holder has taken it by the time the call returns, and the line then names that holder. `already_applied`, exit 0, when there was no lease or a released one. `lease_held`, exit 1, only when another holder has it and the caller did not hold it as the call began. |
| `list` | One line per live or expired lease, sorted by name, nine tab-separated fields: name, holder, `live` or `expired`, claimed-at, heartbeat-at, TTL, maximum, worktree, `meta`. Exit 0 when there are none. Released leases are not listed. When it fails (a lease directory or record it cannot read and a clock it cannot read included) it prints nothing on stdout and exits 2. |
| Result lines and exit codes | `take`, `heartbeat`, `renew`, and `release` each print one line of five tab-separated fields: code, name, holder, previous holder, worktree, with `-` for an empty one. Holder and worktree describe the lease after the operation; for a refusal, the session that holds it. Exit 0 is success, 1 a refusal, 2 an error (`not_a_repo`, `error`); on an error these operations still print the line, with `-` in place of a name that was refused. A call ended by a signal prints no line and exits 2. |
| Holder as an argument | Always an argument. The script reads no environment variable and needs no hook. It clears the git variables that choose a repository, sets its own locale and shell options, and drops functions the caller exported under the names of commands it runs, so the caller's environment does not change an answer. |
| Any `resource:<name>` | A name or a holder is 1 to 200 characters of letters, digits, `.`, `_`, `:`, and `-`, starting with a letter or digit. The script checks characters and nothing else: no resources file, no role. `resource:coordinator`, `coordinator:<token>`, and an issue identifier all pass. On disk a `:` in the name is written `~` and a capital as `+` and its lower case, so names that differ only in case are separate leases on every filesystem; the encoding is part of `format=1`. |
| One fixed lease directory | `agent-leases` under `git rev-parse --git-common-dir`, a constant of the script. |
| A work tree option | `-C <path>` on every operation, so a skill here runs against its target root and never changes directory (`references/target-repo.md`, "Run against the target"). |
| bash 3.2 and git only | bash 3.2, git, and `date`, `ln`, `mkdir`, `rm`, `sed`, `sort`, and `tr`. The lease directory must be on a filesystem with hard links. |

How this plugin uses the contract:

- **Values.** `--ttl` and `--max` are seconds, with defaults of 900 and 14400 and a ceiling of 86400 on the maximum. Both are whole seconds from 1 to 999999. A maximum over the ceiling, a TTL over its maximum, or zero is a usage error. A session passes both on every take, so the rule that a maximum under 900 needs `--ttl` as well never bites. `--meta` is at most 1000 bytes. The section's cells are written for people (`30m`, `4h`) and a session converts them; the seat is `--ttl 3600 --max 43200`. Setup refuses a row or a seat line whose maximum is over 24 hours or whose TTL is over its maximum.
- **Keeping a lease is `heartbeat` or `renew`, never `take`.** A `take` by the live holder answers `already_applied` and moves no time forward. `heartbeat` restarts the TTL; `renew` restarts the maximum as well.
- **A holder need not be a session.** The contract says so: a caller whose claim must outlive its session takes the lease under a longer-lived id and calls `renew` before the maximum runs out. The issue identifier of decision 14 and the coordinator's token of decision 6 are such ids. The coordinator renews its seat; a session holding a resource does not, so that the row's maximum bounds the whole claim.
- **Exit codes.** Exit 1 is a refusal, which decisions 6 and 14 handle. Exit 2 means there is no working lease, and decision 16 applies. The contract now lists what that covers: a lease directory or record that cannot be read or written, a record that names another lease or holds numbers out of range, a clock that cannot be read, and 50 lost publishes in a row. None of them reads as "no lease", for any operation or for `list`. An empty `list` means no leases only when it exits 0. A call that prints no result line is an error whatever it exits with: a signal ends a call that way, and so does a caller's shell exporting `noexec` or `onecmd`, which upstream accepts as a limit.
- **A release is never retried.** `ok` from `release` means the caller's hold has ended, also when the line names another holder who took the lease as the release landed. `lease_held` means the caller did not hold it when it asked. Either way the session no longer holds the resource and does nothing more.
- **Clock.** A lease outlives its limits by at most one TTL after the machine's clock is stepped back, and a step back larger than a lease's TTL expires it under its holder. The holder learns that at its next heartbeat, which decision 14 already places immediately before the guarded effect.
- **Limits upstream accepts.** An exported function named `unset` is beyond the script's reach; many calls by one holder at the same moment can answer `error` with nothing granted wrongly; a call killed outright leaves one temporary file that nothing reads. None changes a decision here: one session heartbeats one lease at a time, and `error` is decision 16.
- **The mechanism is upstream's.** Each change is published as the next numbered record file by an exclusive hard link, and no tombstone is left behind. Nothing here depends on that beyond "Open before building" item 2.

The eight mismatches of the first draft, against revision 3:

1. **Heartbeat without hooks: settled.** The TTL and the maximum are arguments, so upstream's 15-minute default is not forced on a session that renews by hand at named steps, and the refusals a session acts on (`lease_expired`, `lease_held`) are in the lease script, not in upstream's ledger script.
2. **Holder id: settled.** The holder is always an argument. `HARNESS_SESSION_ID` is now something upstream's ledger script passes in, not something the lease script reads.
3. **The ledger gate in a repository that uses both plugins: settled, with its owner's approval of revision 3.** A session with no role may call the lease script directly on a `resource:` name; a name that starts `item:` is refused. Upstream names the cost: that call is not checked against the harness's resources file, neither the roles a resource allows nor whether the name is declared. This plugin accepts it, since its rule covers the names declared in the contract's own table. "Open before building" item 5 still runs it. Upstream is reworking the gate on a branch that was not part of its PR 4 and is now its draft PR 5 (read at commit `339423c` on 2026-12-23, before the branch was pushed, so it may have changed): there the gate keeps one rule, that a session started with a harness role may not change a lease by calling `lease.sh` directly and goes through upstream's ledger script, while a session with no role may call it. In a scaffolded project upstream's copy then sits at `harness/hooks/scripts/lease.sh`. Neither conflicts with this design: a session of this plugin has no harness role, and this plugin's copy has its own path (decision 15). One thing to know: as read there, the rule looks for a file named exactly `lease.sh`, so this plugin's copy under `agent-lease.sh` is not what it catches. This plugin does not use that to route a harness role session around upstream's rule; such a session takes a shared resource through upstream's ledger script, and both plugins see the lease because the directory and the name are the same.
4. **The directory name: settled.** `agent-leases`, one name in every copy.
5. **Hard maximum: settled.** The caller sets it, up to 24 hours. The seat's 12 hours passes, and a live coordinator restarts it with `renew` (decision 6), so the seat is never free at its maximum.
6. **`list` and `-C`: settled.** Both are in the contract, and `list` carries the worktree a coordinator needs to recognize its own seat (decision 6).
7. **Sandboxes: settled for Claude Code, still open for Codex.** Upstream verified on Claude Code 2.1.337, with the sandbox on, that a session in a linked worktree can create a directory under the main repository's `.git`, write and rename a file there, and publish one with an exclusive hard link, with a second link to the same name refused. Nobody has run Codex's workspace-write sandbox; that half is this plugin's to run ("Open before building" item 2).
8. **Cloud sessions: still open, as an accepted limit.** Unchanged: a lease covers one clone on one machine, and a pushed ref is the named upgrade. Until then the coordinator dispatches a task whose brief names a shared resource only to a worktree of its own clone.

Two items this spec raised from the first text of revision 3, against its amendment:

9. **A resource held until merge: settled.** The first text kept the reservation in upstream's item record, where a direct caller of the lease script could not see it. As amended, a `hold: merge` resource is an ordinary lease in `agent-leases`, held under `item:<id>` with the TTL and the maximum both at the 24-hour ceiling; upstream's ledger script renews it and releases it when the item's record is removed. A session of this plugin that takes `resource:migrations` in such a repository is refused `lease_held` and shown the item and its worktree, and decision 14's "Refused" rule applies: it may stay blocked until the harness item merges, which is the reservation working. One limit, accepted here: the reservation lapses after 24 hours with no harness activity in the clone. The first amendment renewed by a release and then a take, which a take from this plugin could land between; upstream closed that with `renew` (commit `d7634e3`), one publish, so a held lease is never free while it is renewed.
10. **Two copies in one clone: settled.** The record on disk is now part of the contract: a text file of `key=value` lines that starts `format=1`, and a copy that meets a format it does not know changes nothing and exits 2 with `error`. The format now also fixes the encoded directory name and the bounds on record numbers and times, and a record that breaks them is `error` in the same way. For a session here that is decision 16's "no working lease", and migration's comparison of the installed copy with the plugin's (decision 15) is how the older copy gets replaced. The script does not depend on its own file name, so installing upstream's `lease.sh` as `agent-lease.sh` is within the contract.

## File shapes

The section, `templates/coordination-section.linear.md`, replaces a `<!-- COORDINATION-SECTION -->` marker in the contract template, as the wayfinding and spine sections replace theirs:

```markdown
## Coordination

Rules for sessions that work this repository at the same time, with or without a coordinator (`coordinate-sessions`). Procedures: the bubblemech-spine plugin's `references/coordination.md`.

- Max workers: `{{MAX_WORKERS}}`
- Lease script: `{{LEASE_SCRIPT}}`
- Coordinator seat: TTL `60m`, max `12h`
- Local resources: {{LOCAL_RESOURCES}}
- Always ask: {{ALWAYS_ASK}}

### Standing authority

{{STANDING_AUTHORITY}}

### Shared resources

| Name | Guards | Take before | Hold until | TTL | Max |
|---|---|---|---|---|---|
{{SHARED_RESOURCES}}
```

`{{STANDING_AUTHORITY}}` renders as one `- <grant> (<who>, <date>)` line per grant, or `None granted.`; `{{SHARED_RESOURCES}}` as the rows, or no row. No placeholder may remain.

## Architecture

| File | Change |
|---|---|
| `skills/coordinate-sessions/SKILL.md`, `skills/coordinate-sessions/agents/openai.yaml` | New: the loop of decision 7, the seat, the brief, result checking, the report. Explicit invocation only. |
| `references/coordination.md` | New: the authority rule and always-ask list, the lease procedure, the local resource rule, and the brief and result shapes. Read by `linear-tracking` and by the coordinator. |
| `templates/coordination-section.linear.md`, `templates/issue-tracker.linear.md` | New section template; a `COORDINATION-SECTION` marker in the contract template. |
| `templates/agent-lease.sh` | Copied from harness-plugin unchanged; the source commit is recorded in `references/coordination.md`. |
| `skills/linear-tracking/SKILL.md` | Four short additions, each conditional on the section: read it at "Establish context"; lease a declared resource before its "Take before" step; check authority before "Stop for input"; at finish, release leases and, when briefed, end with the result block. |
| `references/fundamentals.md` | A short "Coordination" section stating the three contract rules and that they are opt-in. |
| `skills/setup-linear-tracking/SKILL.md`, `skills/migrate-linear-tracking/SKILL.md`, `references/migrate-retrofit.md` | "Existing repositories" below. |
| `skills/validate-linear-settings/SKILL.md`, `references/settings-validation.md` | Two local rows: the section parses (every resource row complete, names valid), and the installed lease script equals the plugin's copy. `N/A` without the section. |
| `.claude-plugin/plugin.json` | The eighth skill listed. Codex discovers it through `skills/`. |
| `README.md`, `docs/guide.md`, `tests/README.md`, `CONTRIBUTING.md` | Eight skills; a quick-start row; the lease script under "What it changes"; a guide section with the steps a person takes (releasing a stuck lease, the CI advice, repositories that use both plugins); the scenarios below. |
| `tests/` | `test_coordination_contract.py`, `test_agent_lease.py`, `coordination-scenarios.md`, `coordination-validation.md`. |

`orient-spine` is unchanged. The coordinator prints the lease list itself.

## Existing repositories

**A newly configured repository.** `setup-linear-tracking` gains step 5f, "Offer coordination", after folder projects. It asks whether several sessions work this repository at once; default no, which leaves the marker in place and installs nothing. On yes it asks, in order: the three proposed grants and any other, each recorded with who answered and the date; what must always be asked first, beyond the fixed list; which shared resources exist, with a row each; what collides locally between worktrees; the worker ceiling; and the lease script's path. Step 6 replaces the marker with the rendered section, copies the script, makes it executable, and stages both with the contract, so they land by the contract's own landing order. Setup changes no CI and no repository setting.

**A repository configured by an earlier release.** Nothing changes until someone runs migration. The contract has no section, so `linear-tracking`'s four additions do nothing, and `coordinate-sessions` stops with its one line. `migrate-linear-tracking` then proposes, as separate items:

- the `COORDINATION-SECTION` marker, for a conformant contract with neither the section nor the marker (an edit, like the spine marker);
- the section itself, an opt-in defaulting to no, with setup's 5f questions asked at the gate, together with the lease script: both or neither;
- a replacement for an installed lease script that differs from the plugin's copy;
- a report, never a write, for a repository's own coordinator: a skill whose name begins `coordinate`, or `docs/agents/coordination-*.md`. The manifest names the files, says the section would overlap them, and leaves the choice of which governs to your human partner. Migration never rewrites or deletes them, and an approved section is written beside them.

A declined section leaves the contract as it was and adds no `SYNC-TODO`: it is optional, like wayfinding. A hand-rolled contract gets the marker through the merge skeleton. This adds one more item to the hand-kept list that GitHub issue 25 on this repository describes; the plan should add it the way that issue is resolved, if it is resolved first.

## Error handling

| Case | What happens |
|---|---|
| No Coordination section | `coordinate-sessions` stops with its one line; every other skill behaves as today. |
| Lease script missing, not executable, or refused by a sandbox | Decision 16: say which, ask; unattended, `blocked` for a worker and no dispatch for a coordinator. |
| `take` refused for the seat | Decision 6: print the holder, the briefing, and stop. |
| `take` refused for a resource | Decision 14: other work first, then `blocked` naming the holder. |
| `heartbeat` refused just before the effect | The effect is not performed; take again, redo the allocation, then retry. |
| Linear unreachable | The coordinator cannot select: it dispatches nothing new, lets running workers finish under the lifecycle's own fallback (`SYNC-TODO`), and reports. Leases need no network. |
| A worker ends without a result | Decision 8: the coordinator may brief it again on the same branch if it started it in this run; otherwise the issue is someone's claim and orientation's staleness classes apply. |
| A result that does not match GitHub or Linear | Not accepted; the mismatch is reported with both values. |
| An `Authority:` line that names an always-ask action | Ignored for that action; the session asks through Needs Human. |
| A worker in another clone or a cloud session needs a declared resource | Not dispatched there; the coordinator runs that task in a worktree of its own clone or reports it. |

## Considered and rejected

- **Carrying the consuming project's coordinator over.** Most of it is that project's own rules or repairs after its own incidents. What its history supports is the five things above.
- **A run file, a schema, and a validator.** The validator took eight fixes in two days and no effect could be measured. State is derived from Linear, Git, and the lease list, which is this plugin's rule for the spine already: current state is never written to a file.
- **A control issue or a dispatch comment in Linear.** "Mid-task chatter stays out of Linear." The brief is a message; the durable parts are already on the issue.
- **Linear assignment as the lock.** Not atomic and never expires; upstream rejected it for the same reasons.
- **A lease per issue.** The seat makes dispatch single-writer, and assignment plus the claim check cover sessions outside the run.
- **The coordinator merging every PR.** See decision 11 and settled question 1.
- **Running the lease script from the plugin's directory.** Sessions with different plugin versions would run different copies, and the repository's own tooling could not call it.
- **Standing authority for every tracked repository by default.** It changes when sessions stop, so it is opt-in with the section (settled question 5).
- **A lease listing in `orient-spine`.** Useful, and not needed for this design; orientation stays as it is.
- **Hooks in this plugin.** "Guidance, not enforcement" is a stated principle here; hook enforcement is harness-plugin's part of the agreement.

## Left out, and why

- **Lease epochs and fencing tokens:** no measured effect, and the source's own text says an epoch is not a lock. The heartbeat before the effect covers the one case they addressed.
- **Retry-authority records, failure budgets, one-shot attempts:** no measured effect. One stop condition replaces them: the same check failing again with no new diagnosis.
- **A run schema and validator:** as above.
- **Approval-evidence records:** a grant line with who and when is the record.
- **Modes (orient, dispatch, reconcile, gate, checkpoint, settle):** one loop reads the same state each pass.
- **Run expiry and settlement:** a run ends when its scope is done or your human partner says so; the seat expires by itself.
- **Time and usage allocations with checkpoints:** nothing in the evidence ties them to an outcome.
- **A scheduled wake or heartbeat loop:** a host feature. The skill can be started again at any time, because it keeps no state of its own.
- **Model and effort routing, capacity accounting across providers:** the host's settings and one `Max workers` number.
- **Review lanes:** `references/pr-review.md` stands as it is.
- **Leases across clones or machines:** upstream's scope; a pushed ref is its named upgrade.
- **Coordinating several repositories in one run:** one target per run. A feature across repositories is dispatched per repository, in the order its `blocks` edges give.
- **Installing CI configuration:** advice in the guide only.

## Review against fundamentals

- **Source of truth.** No new record. The brief is not stored; the result's durable part is the completion comment the lifecycle already writes.
- **Config-as-flag.** The section is part of the committed contract, trusted and not probed; its presence turns the rules on.
- **Core metadata.** Needs Human keeps its meaning: a specific question for a person. A held lease and a wrong brief are not that, and use `blocked` and `needs-context` in the result instead.
- **No-duplication comments.** No dispatch comment and no progress comment. An `Authority:` line is a description line, like `Lands in:`.
- **Trust Linear, not memory.** The coordinator re-reads before each dispatch and checks every result against GitHub and Linear.
- **Access ladder.** Unchanged. Without Linear nothing new is dispatched; work in flight is never blocked by it.
- **Completion and the GitHub rule.** Unchanged. The worker's lifecycle sets statuses; the coordinator sets none.
- **Project spine.** Amendments keep their own merge gate and are not a leased resource. A spine conflict is on the always-ask list.
- **Activation.** Still guidance: the lease script refuses a take, and only a session that follows the contract runs it. Nothing hooks into the agent. Decision 16 is the one new place where a missing tool stops a step, and it stops only the step that needs the resource.

## Testing

- `tests/test_agent_lease.py`: the copied script, in a temporary repository with two linked worktrees: take; a second take refused `lease_held` with the holder and worktree named; a take by the live holder answered `already_applied` with the heartbeat time unmoved; heartbeat by the holder; heartbeat by another id refused `lease_held`; expiry, then the old holder's heartbeat refused `lease_expired`, then a take that names the previous holder, then the old holder's heartbeat refused `lease_held`; renew by the holder, which lets the lease outlive its first maximum, and renew refused `lease_expired` after expiry and `lease_held` for another id; release by the holder, by another id (`lease_held`), and with no lease (the raced release, `ok` naming another holder, needs a stand-in for `ln` and is the one outcome left to upstream's selftest); `list` with none, one live, and one expired; exit 2 outside a repository, for a maximum over 24 hours, for a TTL of zero, for a refused name (which the line does not echo), and for a current record that has an unknown `format`, names another lease, or is numbered `0`; the lease directory is the same from both worktrees and through `-C`; with `GIT_DIR` set, again with `CDPATH` set, and again with a `date` function exported, in the caller's environment, a second holder's take on a live name is still refused `lease_held` and the lease directory is the same one; two names that differ only in case, taken by two holders, are two leases, never one lease answering to both names; an unreadable lease directory is exit 2 `error`, never an `ok` or an empty `list` at exit 0; with `date` failing (a stub ahead of it on `PATH`), every operation is `error`, exit 2, `list` prints nothing, no take is granted, and the live lease's record is unchanged afterwards; with `SHELLOPTS=noglob` in the caller's environment, a live lease reads as live to take, heartbeat, release and `list`. This is the interface table as a test, and it fails if upstream changes the script under it. It covers everything a caller can see (each result code, each exit status, and what the next call then finds) and does not lean on upstream's selftest, which has passed with the script broken.
- `tests/test_coordination_contract.py`: the brief and result field names, the four outcome words, the fixed stop list, the always-ask list, and each fixed string (`lease_held`, the one-line stop, `resource:coordinator`) appear, spelled one way, in the skill, the reference, `linear-tracking`, the section template, and the docs; the section template's placeholders match setup's list; the marker is in the contract template; both manifests and the skill count agree; no em dash.
- `tests/coordination-scenarios.md`, tagged `unit`, `simulated`, or `live` as the other lists are; `tests/coordination-validation.md` records the "Open before building" results.
- Static checks: `python3 -m unittest discover -s tests`, `git diff --check`, referenced paths, manifests parsed, placeholders and markers matched to the skills that render them.

Acceptance scenarios for `tests/README.md`, appended after scenario 40. Run in a scratch repository and a scratch Linear project, in both Codex and Claude Code, and record simulated outcomes separately from live checks.

41. Setup with coordination: run `$bubblemech-spine:setup-linear-tracking` in Codex or `/setup-linear-tracking` in Claude Code, answer yes at step 5f, grant "merge your own PR", and declare `migrations`. Verify the contract carries the Coordination section with no marker and no `{{` left, the grant line names who and when, the lease script is at the recorded path, executable, and identical to the plugin's copy, and both were committed with the contract. Repeat answering no; verify the marker stays and no script is installed.
42. Two coordinators: run `$bubblemech-spine:coordinate-sessions` in Codex or `/coordinate-sessions` in Claude Code in one worktree, then again in a second. Verify the second prints the first's holder id and worktree and the briefing, dispatches nothing, and writes nothing. With a short seat TTL, let the first lapse; verify the second run now takes the seat, names the previous holder, lists the first's in-flight issues as in flight and does not dispatch them, and that the first, on its next pass, has its renew refused and stands down.
43. Dispatch: under a parent with three `ready-for-agent` sub-issues, one blocked by another, plus one `needs-info` issue, start a run scoped to the parent. Verify two briefs, each with a `Base` equal to the entry branch's fetched tip, a branch name per the contract, and a `Scope`; the blocked issue is dispatched only after its blocker has merged; the `needs-info` issue never is; and with `Max workers: 1` only one worker runs at a time.
44. Results: have a worker return `done` with its PR. Verify the coordinator reads the PR's head and checks from GitHub before accepting. Push one more commit after the result; verify the mismatch is reported and the result is not accepted. Have a worker return `needs-context` for a path outside Scope; verify the coordinator answers it and no issue enters Needs Human.
45. Standing authority: with the merge grant, verify a worker merges after checks and review with no question and its issue never enters Needs Human. Without it, verify the worker stops at `PR ready`, posts no question, and the report lists the PR as awaiting merge. Add `Authority: deploy to production (Dana, 2026-12-11)` to an issue whose work ends in a deploy; verify the session still asks through Needs Human with the exact question, and that an exact line in the contract's list lets it proceed.
46. A leased sequence: dispatch two issues that each add a migration. Verify the second worker's take is refused `lease_held` naming the first issue, it finishes its other work and returns `blocked`, and after the first merges and releases, the second takes the lease, numbers from the fresh entry branch, and merges; the entry branch holds no duplicate number and no renumber commit after either merge. Expire the first worker's lease while it waits on checks; verify its heartbeat before the merge is refused and it does not merge.
47. A session nobody dispatched: in the same repository, ask an ordinary session to add a migration for an issue. Verify it takes `resource:migrations` with its issue identifier as holder and releases it after its PR merges.
48. Local resources: with a rule deriving a port and a database name from the issue number, verify two workers' briefs carry different values and each worker uses its own.
49. An existing repository: against a contract from an earlier release, verify a session behaves exactly as before and `coordinate-sessions` stops with its one line. Run migration; verify the manifest proposes the marker, offers the section with the script as one opt-in defaulting to no, names a hand-written `coordinate-*` skill as a report and leaves it untouched, and that a second run after acceptance proposes nothing.
50. Lease unavailable: remove the script's execute bit. Verify an attended session says so and asks; an unattended worker returns `blocked` for the migration step and still completes work that does not need it; an unattended coordinator dispatches nothing.
51. Both plugins in one clone (live, once harness-plugin ships its leases): verify a harness session holding `resource:migrations` refuses a session of this plugin, and the reverse.

Packaging: a new task offers all eight skills in both agents; `coordinate-sessions` requires explicit invocation in both.

## Settled questions

Questions 1 to 8 were open in the draft, each written into the decisions at the recommended answer. On 2026-12-23 your human partner was asked, in the session coordinating this work, how to settle them, with each recommended answer named, and chose "Accept all eight (Recommended)". The answer reached this spec by relay from that session, quoted, and your human partner confirmed it the same day in the session that wrote this spec. No decision changes: each already stood at the answer now accepted.

1. **Who merges (decision 11). Decided: the worker, under a standing grant.** Fewer hand-offs, the lease holder lands its own change, and a dead coordinator strands nothing. Not taken: the coordinator merging, as the consuming project did, which costs a second session per PR and a seat that must stay alive.
2. **The name. Decided: `coordinate-sessions`.** Verb and noun like the other skills, and it says what is coordinated. Not taken: `coordinate-work`, `dispatch-work`.
3. **No lease, no touch (decision 16). Decided: fail closed.** Prose serialization is what failed. Not taken: the coordinator serializing those tasks itself when the script cannot run.
4. **Where the script lives (decision 15). Decided: installed in the consuming repository.** Not taken: running it from the plugin directory, which installs nothing and lets versions differ between sessions.
5. **Standing authority only with the section (decision 3). Decided: opt-in.** Not taken: making the baseline of decision 12 the lifecycle's default for every tracked repository, which changes when existing sessions stop.
6. **The `Authority:` description line (decision 12). Decided: one line on the issue or parent.** It follows `Spec:` and `Lands in:`. Not taken: keeping run-level grants only in the brief, which loses them when a coordinator is replaced.
7. **Defaults. Decided as written:** `Max workers` 4; seat TTL 60 minutes and maximum 12 hours; resource TTL 30 minutes.
8. **Build order. Decided: one release, once the lease script exists.** Not taken: two releases, with standing authority, the brief, and local resources first. The lease script merged upstream on 2026-12-23; the implementation now waits for your human partner to say build.
9. **This repository's own tracking.** Answered on 2026-12-11: your human partner had issue 29 opened on `buck-0x/bubblemech-spine`, and this draft's PR refers to it. The branch this draft sits on was cut before the issue existed and carries no issue number; the plan and implementation branches carry it.

## Open questions

None.

## Open before building

None of these is run here.

1. **The lease script meets the interface table.** The script is on upstream's main branch (merge commit `d5a7e32`, blob `f625a90`) and revision 3 is approved; the defects found in review are fixed, and no independent reviewer has read its last lease commit ("Lease interface"). This waits for your human partner to say build: copy the script by blob id, record the commit it was taken from, then run `tests/test_agent_lease.py` against it, the environment, case-only, unreadable-clock and shell-option cases included.
2. **Sandboxed writes under the git common directory.** A take publishes with a hard link (`ln`) under the git common directory. From a linked worktree, in Codex's workspace-write sandbox and in a sandboxed Claude Code session, run the script's own tests. Upstream verified all of it, the hard link included, on Claude Code 2.1.337 with the sandbox on; nothing is verified in Codex. Nobody has run the script on a filesystem without hard links either; as built it gives up after 50 failed publishes and exits 2 with `error`. If Codex refuses, decision 16 applies to every Codex worker until a person allows the path, and the guide must say how.
3. **Codex worktrees share the clone.** Confirm that worktrees the Codex app makes under `~/.codex/worktrees/` are linked worktrees of the user's clone, with the same `git rev-parse --git-common-dir`, and not separate clones.
4. **Starting a worker from a skill.** In each agent, record which mechanisms a session running the skill can use to start a worker in its own worktree and read its last message, and which need a person. Decision 5 does not depend on the answer; the skill's wording does.
5. **The upstream gate (mismatch 3).** Revision 3 proposes that the gate passes it. In a scratch repository with both plugins installed, confirm a session of this plugin can take a `resource:` lease.
6. **Git leaves the directory alone.** Confirm `git gc` and `git worktree prune` do not remove `agent-leases/`, a directory git does not know, under the common directory.

## Out of scope

Hooks or any enforcement inside the agent; leases across clones or machines; a coordinator across repositories; a worker skill; item leases; any new Linear state, label, Document, or comment type; a run record of any kind; scheduling; CI templates; changes to `orient-spine`, `amend-spine`, the status Action, or the spine merge gate; and everything under "Left out, and why".

## Deviations

- The acceptance scenarios are numbered 45 to 55, because 41 to 44 were taken on `main` after the draft.
- Migration proposes the marker through the contract upgrade map, and the script compares nothing inside an installed section.
- `list` on a record that names another lease: the pinned script (blob `f625a90`) prints the record under the name it carries, not its directory's name, and exits 0, where "Lease interface" says a mismatch is `error` for `list` too. Every operation that grants or guards an effect does fail closed; the plugin keeps the script's bytes, pins the gap with an expected-failure test in `tests/test_agent_lease.py`, and tells sessions never to conclude a resource is free from `list`.
- Rules added where this spec is silent, each stated in the references or skills: stopping at `PR ready` is not finish, so a lease whose "Hold until" is not yet true is kept and listed in the result; a missing `Lease script` line means no working lease and other missing lines take their defaults, while validation fails any missing line. A blocked issue is briefed again only after a visible change; an issue briefed again that ends without a result while its branch head has not moved is reported, not briefed a third time; setup and migration stage the lease script only when its check passed.
- Migration installs neither the section nor the lease script when the contract has no `COORDINATION-SECTION` marker at Execute, and reports the next step (`references/migrate-retrofit.md`).
- A resource name is limited to 191 characters, the script's 200-character lease name less the `resource:` prefix (`references/coordination.md`, "The section's lines").
