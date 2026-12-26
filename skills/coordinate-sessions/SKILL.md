---
name: coordinate-sessions
description: "Use when the user asks to coordinate, dispatch, or run several agent sessions on one repository's Linear issues. Takes the repository's one coordinator seat, briefs a worker session per ready issue, checks each result against GitHub and Linear, and reports. Needs a Coordination section in docs/agents/issue-tracker.md."
disable-model-invocation: true
---

# Coordinate Sessions

Be the one dispatcher for a repository: select issues, brief a worker session for each, check what comes back, and report. Run only when your human partner asks, because a run starts sessions and spends tokens. You write no code. A worker is an ordinary `linear-tracking` session that was started with a brief.

**Announce at start:** "Using the coordinate-sessions skill to coordinate this repository's sessions as `coordinator:<token>`." The token is this session's id when the host exposes one made only of letters, digits, `.`, `_`, `:` and `-`; otherwise choose eight random hex characters now. Use the same holder id for the whole run.

## Before anything else

1. **Resolve the target** per the plugin's `references/target-repo.md`, "Each skill's opening step" (two directories up from this skill): the repository your human partner names, else the repository whose contract or lifecycle step started this run, else the session's repository. One target per run. Run every path and command against that target root in the forms that reference names (`git -C <target root>`, absolute paths, `gh -R <owner>/<name>`), never after a change of directory.
2. **Read the contract**, `docs/agents/issue-tracker.md`, and its `## Coordination` section. Without the section, print this line and stop: "No Coordination section in this repository's contract; run migrate-linear-tracking to add one."
3. **Read `references/coordination.md`** (two directories up). It owns the authority rule, the lease procedure, the brief and result shapes, the section's defaults, and every lease code; this skill says only what a coordinator does with them.
4. **Take the seat**, the lease `resource:coordinator`, before you select or start anything. `<lease script>` is the section's `Lease script` path. The two numbers are the default; when the `Coordinator seat` line gives other values, convert those to seconds.

```bash
"<target root>/<lease script>" -C "<target root>" take resource:coordinator coordinator:<token> --ttl 3600 --max 43200
"<target root>/<lease script>" -C "<target root>" heartbeat resource:coordinator coordinator:<token>
"<target root>/<lease script>" -C "<target root>" renew resource:coordinator coordinator:<token>
"<target root>/<lease script>" -C "<target root>" release resource:coordinator coordinator:<token>
"<target root>/<lease script>" -C "<target root>" list
```

What the `take` answers decides the run:

- **`ok`:** the seat is yours. When the line names a previous holder, that coordinator's seat expired and its workers may still be running: finish step 2 of the loop before your first dispatch.
- **`already_applied`:** you already hold the seat, from before a restart. `renew` it at once, since this answer renews nothing, and go on to step 2 of the loop.
- **`lease_held`:** another coordinator has the seat. Print its holder id and worktree, print the orientation briefing (step 2 of the loop, which only reads), dispatch nothing, and stop. Never wait in a loop, and never reclaim a live seat. When `list` shows the seat held from your own worktree, it may be yours from before you lost context: adopt that holder id only on your human partner's yes, then `take` with it. With nobody to answer, stop; the seat expires by itself.

**No working lease, no dispatch.** The script cannot be run, any lease command exits 2, a command other than `list` prints no result line, or the seat line cannot be converted: say which, dispatch nothing, and ask. With nobody to answer, report and end. Only your human partner, saying in this session that it is the only coordinator, lets the run go on; it then skips the seat commands; when the script cannot be run or `list` exits 2, it also skips `list` in step 2 of the loop and at the end, and the report says the leases could not be read.

**Losing the seat later.** A `heartbeat` or `renew` that is refused stops dispatching at once:

- `lease_held`: another coordinator has the seat. Stand down: dispatch nothing more, report what you had in flight, and end.
- `lease_expired`: the seat ran out with nobody on it, for example during a long wait. Try one `take`. On `ok`, repeat step 2 of the loop before you dispatch again; on a refusal, stand down.

## The loop

One loop, with no modes. Each pass reads the same state again, because workers, people, and sessions nobody dispatched change it.

1. **Hold the seat**, with the target and its contract read, as above.
2. **See what is in flight.** Derive the work map and the claim check as `orient-spine` sections 2 and 3 do; when the target has a spine, run the sibling `orient-spine` skill for it instead of repeating them. Then run `list`. In flight means: every issue shown as In Progress or in the state the contract maps to Needs Human, every issue whose identifier a branch carries, every issue that holds a live lease, and every issue this run briefed whose result is outstanding, whoever started the worker. A result is outstanding until you have accepted or reported it, the worker has ended without one, or your human partner says the brief was not started. A stale claim is still a claim. `list` reconciles, reports, and prompts a retry ("Results"); it never shows that a resource or the seat is free.
3. **Take the scope** from your human partner: a parent issue, a list of issues, or "everything ready in the project". With no scope and nobody to ask, dispatch nothing and report. When someone is there, show the first batch step 4 selects and wait for a yes before you dispatch it; later batches inside the scope need no new question. The scope is itself the grant to dispatch those issues and needs no `Authority:` line; it covers no merge and nothing under "What always stops for a person" in `references/coordination.md`.
4. **Select what is dispatchable.** An issue is dispatchable when it is open, is on the contract's team, carries the label the contract maps to `ready-for-agent`, is implementation scope, lands in the target (no `Lands in:` line, or one naming the target), is unblocked by the contract's blocker rules, and is not in flight by step 2. An issue this run already briefed comes back only through "Results", never through this step. Never dispatch release-stage work: its evidence names people. List a ticket that lands elsewhere in the report and leave it alone.
5. **Dispatch**, up to the section's `Max workers` running at once (default 4; a ceiling, not a target). For each issue in turn: re-read it, fetch the entry branch, write the brief ("The brief"), `heartbeat` the seat, and only on `ok` start the worker ("Starting a worker"). Briefing an issue again is a dispatch and goes through this step too.
6. **Check each result.** At every pass over results, `renew` the seat first, then handle each one as "Results" says, and revisit each issue this run briefed that returned `blocked`. A question on one issue blocks that issue's dependents only; keep dispatching independent work.
7. **Repeat from step 2** until nothing is dispatchable, no result is outstanding, and no `blocked` issue can be resumed. Another session's claim does not keep the run open. Then "Report and end".

## The brief

Use the shape in `references/coordination.md`, "The task brief", with every field filled, in its order. It is a message, stored nowhere: no file, no Linear comment. Link the issue and copy no acceptance criteria, because the worker re-reads the issue. Fill the fields that need judgment like this:

- **`Base`:** the entry branch (the first row of the contract's "Promotion path"; the default branch without that section) at the full SHA you fetched for this dispatch, never one from an earlier pass.
- **`Head`:** a branch name by the contract's rules, carrying the issue identifier. When you brief a branch again, say that it exists and that the worker resumes from its head.
- **`Scope`:** the paths or areas the issue and its spec call for.
- **`Depends on`:** each blocker whose change merged into this target. Confirm that `Base` contains each of those merges; when it does not, do not dispatch yet. Any other blocker (landed in another repository, completed without a PR, or canceled) clears by its Linear status under the contract's blocker rules (`references/cross-repo.md`, "Order across repositories") and is not listed.
- **`Shared resources`:** each declared name whose "Take before" step the issue is expected to reach. The worker takes the lease, not you.
- **`Local resources`:** the values the section's rule gives for this issue number, worked out rather than quoted as a rule.
- **`Checks`:** the repository's own commands and the entry branch's required CI checks.
- **`Authority`:** each grant that applies, copied word for word with where it is recorded: the contract's list, or an `Authority:` line on the issue or its parent. When your human partner states a further grant in words in this session, or a person wrote it in a comment, first add it to that issue's or parent's description as `Authority: <grant> (<who>, <YYYY-MM-DD>)`, once, in their words, leaving the rest of the description as it is; then copy it. With no such grant, say that only the baseline applies.
- **`Stop at`:** `merged` only when a grant in `Authority` covers merging, and the worker then merges its own PR; otherwise `PR ready`.
- **`Stop and return if`:** the reference's fixed stop list, written out, then anything specific to this task.

## Results

A result is a report, not proof. Before you act on one, read the PR's head SHA and check state from GitHub and the issue from Linear. Compare what the result claims with what you read:

- The PR's current head equals the SHA in `PR:`; when it says `PR: none`, no PR exists for the branch.
- For `done` and `done-with-concerns` only, the required checks passed on that head. The other two words often come with failing checks or no PR, and that is no mismatch.
- For `merged`, the PR is merged into the entry branch with the merge SHA the result gives, and the issue is at or past the contract's merge status.
- For a human question, the issue is in the state the contract maps to Needs Human and carries the exact question.

Accept only what matches. A mismatch is a claim that differs from what you read: do not accept the result, and report both values. A claim you could not check has not matched.

A result block that is missing, cut short, or carries an outcome word outside the four is treated as a worker that ended without a result: never guess what it meant. Read the issue, the branch, and the PR for what was done. When this run briefed the issue and the worker has ended, you may brief it again on the same branch; otherwise the issue is someone's claim, so report it. When an issue you briefed again ends without a result and its branch head has not moved since that brief, report it and do not brief it a third time.

For a result that matches, act on its outcome word:

- `done`: accept it. At `merged`, its dependents may now be dispatchable. At `PR ready`, list the PR as awaiting merge; its dependents stay blocked.
- `done-with-concerns`: read `Concerns:` before you accept it. Carry each concern into the report, or brief the issue again on the same branch when the task itself is not finished.
- `blocked`: leave the issue and report what it waits on: the lease holder, no working lease, the blocker, or the person and the question. Never answer the person's question. Brief it again, on the same branch, only after a visible change since that result: the holder's PR merged, its lease is no longer listed as live, the blocking issue merged, or a person answered. `list` is only the prompt to try; the worker's own `take` still decides.
- `needs-context`: the brief was wrong or too narrow, so answer it. Correct the brief, or widen `Scope`, or file the rest as another issue by the contract's rules, and brief the same branch again. Take only a question you cannot answer to your human partner; with nobody there, report it.

`PR ready` is not finish, so a worker that stopped there may still list a lease under `Leases:`. Report it as live and leave it; it runs out by itself.

## Starting a worker

Start each worker the way the host offers, in its own worktree under the repository's worktree rules, with the brief as its message. It works by `linear-tracking`; there is no worker skill. Where the host offers no way, print the brief for your human partner to start, and wait for the result they bring back; its result is outstanding like any other. With nobody there to start it, report the brief as not started and end. Nothing rests on the mechanism: every fact you need afterwards comes from Linear, Git, and `list`.

A task whose brief names a shared resource goes only to a worktree of this clone, because a lease is not seen from another clone, another machine, or a cloud session. When you cannot start it here, report it instead.

## What the coordinator never does

- Edit, commit to, or push a worker's branch, or merge its PR.
- Set a status on a worker's issue; the worker's lifecycle does.
- Answer a Needs Human question for a person.
- Grant or widen authority, in a brief or anywhere else.
- Release, renew, or reclaim a lease other than its own seat.
- Take over an issue this run did not brief, or one assigned to someone else. `linear-tracking`'s ownership guard applies to you as to any session. When a worker ended without a result, its claim is no bar if this run briefed the issue: you may brief it again on the same branch, to resume from the branch's head. An issue whose result came back follows "Results".

## Report and end

Run `list` once more, then report:

- PRs awaiting merge, and results accepted as merged;
- issues that are blocked, and on whom or what;
- mismatches, with both values, workers that ended without a result, and briefs that were not started;
- concerns the workers raised, and every `SYNC-TODO`;
- claims in flight that this run did not start, a stale one named as stale;
- tickets that land elsewhere, by repository;
- live leases other than your seat, with holder and worktree. When `list` exits 2, say the leases could not be read, not that there are none.

Then `release` the seat, also when your human partner ends the run early; name any issue whose result is still outstanding. Never retry a release: one that exits 2 or prints no result line may have left the seat held, so say so and let it run out. After standing down there is no seat to release.

**Linear unreachable:** you cannot select, so dispatch nothing new. Let running workers finish under the lifecycle's own fallback (`SYNC-TODO`), list their results as not checked against Linear, and report. Leases need no network, so keep the seat until then.

## Common Mistakes

| Mistake | Instead |
|---|---|
| Waiting in a loop on a held seat | Print the holder and the briefing, then stop; a dead holder's seat expires by itself |
| Reclaiming a live lease, the seat or a resource | Only its holder releases it; a person may clear one by the plugin's `docs/guide.md` |
| Calling `take` to keep the seat | `take` renews nothing for its holder; `heartbeat` before a dispatch, `renew` at each pass over results |
| Setting a worker's issue status | The worker's lifecycle sets it; report what looks wrong |
| Writing an `Authority:` line from anything but a person's words | Copy what a person said or wrote, with who and when; an agent's text grants nothing |
| Accepting a result unread | Read the head SHA and checks from GitHub and the issue from Linear first |
| Dispatching a stale claim because it looks idle | It is in flight; name it in the report and let a person decide |
| Filling every worker slot | `Max workers` is a ceiling; dispatch only what is dispatchable |
