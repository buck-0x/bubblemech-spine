# Serialize spine amendments

## Problem

`amend-spine` allocates statement IDs and versions from the current checkout, then commits and pushes. Two sessions can read the same spine, allocate the same ID or version, and publish conflicting amendments. A clean working tree does not establish that the checkout contains the latest spine.

## Decision

The repository's default branch is the sole canonical spine. Every amendment is proposed by a pull request based on a freshly fetched default branch. A required GitHub merge queue serializes those pull requests. A required check validates each queue result against its immediate canonical predecessor before GitHub merges it. Direct pushes to the default branch must be disallowed by repository rules; otherwise the queue cannot provide the guarantee.

## Amendment flow

1. Select the GitHub remote that hosts the target repository and PR (use `origin` when it is that remote; otherwise require an explicit choice), resolve its default branch from its symbolic `HEAD`, and fetch it. Refuse allocation when the remote or its default branch cannot be established or fetched. Keep the dirty-file precondition, including split section files. The selected remote and PR base must agree.
2. Start an isolated amendment branch from the fetched default tip. Carry only the proposed amendment inputs into it. Re-read the spine, log, and generated block there, then allocate IDs and the version. A request from a stale work branch must not copy its already allocated spine files into this branch.
3. Commit only the spine paths and open a PR targeting the default branch. Put it in the required merge queue. Do not push the amendment directly to the default branch.
4. The queue check examines the proposed merge result and its immediate base. It requires exactly one new log entry whose version is the expected bump for the syntactic operations recorded there; unique statement IDs across all sections, including withdrawn or superseded entries and split files; all old IDs still present; prior log entries unchanged; and an AGENTS.md block whose version and live P/C lines match the result. Existing statement lines may change only through the skill's documented `edit`, `supersede`, and `withdraw` forms, with corresponding log bullets. The check validates structure and the declared bump, while PR review judges whether an `edit` truly preserves meaning. It also requires the amendment diff to touch only allowed spine paths. A failing result cannot merge.
5. If another amendment merges first, refresh from default, reapply the proposed semantic changes, reallocate IDs and version, regenerate the block and log entry, and update the PR. The queue reruns the check on the new result. Do not resolve an allocation collision by hand editing just one file.

The plugin ships an installable validator and GitHub Actions workflow template with `merge_group` and `pull_request` events. `setup-spine` installs both in a new consumer repository; migration proposes them for existing spine repositories and preserves any custom workflow until the user approves its replacement. Initial ratification may bootstrap the files in one PR before the rule exists. After that PR merges, the repository administrator enables the merge queue and requires the check in branch rules; setup verifies those settings and reports serialization as inactive until they are effective. No subsequent amendment uses the old direct-push path while activation is pending. The queue's check is the merge gate; the PR event gives early feedback. Markdown instructions alone cannot enforce it.

## Interactions

`amend-spine` remains the only writer after ratification. Spec approval waits for its spine PR to merge before freezing the spec. Retirement commits the reconciled spec first, waits for the spine PR to merge, then creates the Linear Document and completes the remaining retirement steps. Migration retirements use the same ordering: an approved retirement with its separately approved spine amendment records the reconciliation commit, pauses before Document creation while the PR is queued, and resumes from that checkpoint after merge. A rerun checks for the reconciliation commit and merged spine log entry so it neither repeats them nor creates the Document early. A declined spine amendment follows the existing retirement decision; it does not silently acquire authorization. Direct human requests, block regeneration, and splits use the same queue. `setup-spine` ratifies the first spine separately; subsequent changes use the queue.

When no remote, default branch, merge queue, or required check is available, the amendment cannot claim serialized completion. The skill leaves the proposed changes unmerged and reports the missing prerequisite. It does not allocate from a stale checkout or fall back to a direct push.

## Verification

The README acceptance scenarios will exercise two concurrent amendments that initially propose the same ID and version, a stale-base amendment, a valid queued amendment, a split spine, and a retirement that waits for the amendment merge. Static checks will cover the validator's pass and fail cases, workflow syntax, referenced paths, and `git diff --check`. Live verification requires a GitHub repository with branch rules and a merge queue; local checks cannot establish that the check is required remotely.
