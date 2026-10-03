# Automated PR review lifecycle

Date: 2026-10-03
Status: Implemented locally; live acceptance pending. Approved by the user's “go” after the six-point recommendation

## Design

Extend the existing lifecycle at PR submission, review resumption, and completion. A conditional reference holds discovery, evidence collection, feedback handling, and repeat-review steps. The tracker template carries the minimum completion rule for sessions following the contract directly. Setup includes it; migration proposes a separate exact section edit for existing contracts, preserving custom review policy on decline.

Identify required automated reviews from repository instructions, workflow definitions, and applicable branch rules. Bind evidence to the current PR revision, allowing documented test-merge/queue commit associations. Read both execution results and reviewer findings; classify and address valid in-scope findings before checking the new revision. Successful execution alone does not prove approval. Missing or skipped review remains unresolved unless the repository explicitly exempts it. Optional workflows do not become requirements merely by existing.

Machine waiting follows the ordinary review flow. Needs Human requires an exact decision or approval question. Preserve existing integration-driven state transitions and ownership guards. Revise the same completion summary with PR, revision, review evidence and outstanding items. Respect existing authorization for pushes, triggers, comments, workflow changes, and merges. No background watcher or runtime enforcement is added.

## Acceptance

Exercise stale revision, successful execution with findings, missing draft trigger, queued review, revised summary, merge-commit evidence, explicit exemption, partial reads, failed runs, and setup/migration preservation. Instruction simulations and scratch-file tests are separate from live GitHub/Linear acceptance.
