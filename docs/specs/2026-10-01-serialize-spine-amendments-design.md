# Serialize spine amendments

## Problem

`amend-spine` allocates statement IDs and versions from the current checkout, then commits and pushes. Two sessions can read the same spine, allocate the same ID or version, and publish conflicting amendments. A clean working tree does not establish that the checkout contains the latest spine.

## Decision

The repository's default branch is the sole canonical spine. Every amendment is proposed by a pull request based on a freshly fetched default branch. A required GitHub merge queue serializes those pull requests. A required check validates each queue result against its immediate canonical predecessor before GitHub merges it. Direct pushes to the default branch must be disallowed by repository rules; otherwise the queue cannot provide the guarantee.

## Amendment flow

1. Resolve the default branch from the remote's symbolic `HEAD`, fetch it, and refuse allocation when the remote or its default branch cannot be established or fetched. Keep the dirty-file precondition, including split section files.
2. Start an isolated amendment branch from the fetched default tip. Carry only the proposed amendment inputs into it. Re-read the spine, log, and generated block there, then allocate IDs and the version. A request from a stale work branch must not copy its already allocated spine files into this branch.
3. Commit only the spine paths and open a PR targeting the default branch. Put it in the required merge queue. Do not push the amendment directly to the default branch.
4. The queue check examines the proposed merge result and its immediate base. It requires a single log entry for the new version; a strictly advancing version of the correct bump; unique statement IDs across all sections, including withdrawn or superseded entries and split files; append-only history for prior log entries and statement IDs; and an AGENTS.md block whose version and live P/C lines match the result. It also requires the amendment diff to touch only allowed spine paths. A failing result cannot merge.
5. If another amendment merges first, refresh from default, reapply the proposed semantic changes, reallocate IDs and version, regenerate the block and log entry, and update the PR. The queue reruns the check on the new result. Do not resolve an allocation collision by hand editing just one file.

The plugin ships an installable validator and GitHub Actions workflow template with `merge_group` and `pull_request` events. `setup-spine` installs both in a new consumer repository; migration proposes them for existing spine repositories and preserves any custom workflow until the user approves its replacement. The queue's check is the merge gate; the PR event gives early feedback. Repository administrators must enable the merge queue and require the check in branch rules. Setup verifies that configuration before declaring serialization active. Markdown instructions alone cannot enforce it.

## Interactions

`amend-spine` remains the only writer after ratification. Spec approval waits for its spine PR to merge before freezing the spec. Retirement commits the reconciled spec first, waits for the spine PR to merge, then creates the Linear Document and completes the remaining retirement steps. Migration retirements use the same ordering. Direct human requests, block regeneration, and splits use the same queue. `setup-spine` ratifies the first spine separately; subsequent changes use the queue.

When no remote, default branch, merge queue, or required check is available, the amendment cannot claim serialized completion. The skill leaves the proposed changes unmerged and reports the missing prerequisite. It does not allocate from a stale checkout or fall back to a direct push.

## Verification

The README acceptance scenarios will exercise two concurrent amendments that initially propose the same ID and version, a stale-base amendment, a valid queued amendment, a split spine, and a retirement that waits for the amendment merge. Static checks will cover the validator's pass and fail cases, workflow syntax, referenced paths, and `git diff --check`. Live verification requires a GitHub repository with branch rules and a merge queue; local checks cannot establish that the check is required remotely.
