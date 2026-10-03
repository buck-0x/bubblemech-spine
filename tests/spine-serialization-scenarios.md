# Spine serialization acceptance scenarios

Use a scratch GitHub repository with a real default branch, the installed workflow and validator, direct pushes blocked, `validate-spine` required, and the merge queue enabled. Record the PR URLs and queue check results. The local unit tests in `tests/test_validate_spine.py` cover validator logic; they do not establish that branch rules are active.

1. **Fresh allocation.** From a work branch whose spine is behind default, request an `A` addition. Verify `amend-spine` fetches default and allocates the next unused `A` ID and version from that tip. The PR targets that same default branch and contains only spine paths.
2. **Concurrent additions.** Start two amendment requests from the same default tip, both proposing the same next `A` ID and minor version. Queue the first and then the second. Verify the second cannot merge with duplicate ID/version. Refresh it from the new default tip, reapply its semantic change, and verify it receives the following ID/version and then merges.
3. **Stale version.** Submit a spine PR with a log entry and header version computed from an older default tip. Verify the required queue check fails and the PR cannot merge, even if its earlier PR check passed.
4. **Split files.** Split a spine into section files with a patch bump and a split log bullet. Verify moved IDs remain unique and the generated P/C excerpt matches. Repeat with a duplicated ID in a split file; verify rejection.
5. **Unrelated PRs.** Queue a code-only PR before a valid spine PR. Verify the code PR passes the spine check as a no-op and the spine PR validates against the queue result. A spine PR containing unrelated code fails its PR check.
6. **Retirement checkpoint.** Approve a retirement with a spine amendment. Verify the reconciliation commit lands first, no Linear Document or file deletion occurs while the spine PR is queued, and rerunning after merge resumes without duplicating the reconciliation or amendment.
7. **Inactive gate.** Disable the required check in the scratch repository. Verify `amend-spine` reports serialization inactive and does not push directly to default or declare the amendment complete.
