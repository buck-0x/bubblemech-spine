# Serialized Spine Amendments Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [x]`) syntax for tracking.

**Goal:** Allocate spine statements from one fresh default branch and reject duplicate or stale amendments before merge.

**Architecture:** Install a portable Python validator and GitHub Actions workflow in consuming repositories. The amend skill builds a spine-only PR from the fetched default branch; GitHub's required merge queue runs the validator on each proposed merge result. Setup and migration install the gate, while retirement flows wait for a merged amendment.

**Tech Stack:** Markdown skills and templates, Python 3 standard library, GitHub Actions, Git CLI.

## Global Constraints

- Default branch is the sole canonical spine; direct pushes to it must be blocked by repository rules.
- Initial ratification may bootstrap the workflow in a PR; serialization is inactive until the merge queue and required check are enabled.
- Existing statement IDs and prior log entries persist. `edit`, `supersede`, and `withdraw` may change an existing line only in their documented forms.
- Keep lifecycle work and consuming Powertrain repositories out of this change.

---

### Task 1: Merge-result validator

**Files:** Create `templates/validate-spine.py`; create `tests/test_validate_spine.py`.

**Interfaces:** `python3 .github/scripts/validate-spine.py BASE_SHA HEAD_SHA` exits zero for one valid amendment, nonzero with a specific diagnostic otherwise. It reads both revisions through Git and validates the resulting files.

- [x] Write tests that make temporary Git repositories with a ratified spine, then assert acceptance of a valid add and rejection of duplicate IDs, stale version, altered old log entry, mismatched block, and unrelated changed paths. Run `python3 -m unittest tests/test_validate_spine.py`; expect failures before the validator exists.
- [x] Implement parsing of spine header, sections (including split section files), statement IDs, log headings and bullets, and generated block. Compare base and head; require exactly one added log entry, correct syntactic version bump, preserved prior IDs and log text, unique IDs, correct block, and only permitted paths. Run the test command; expect pass.
- [x] Add a split-spine and supersede/withdraw/edit fixture to ensure legitimate forms pass. Run the test command; expect pass. Commit the validator and tests.

### Task 2: Installable queue workflow and setup/migration

**Files:** Create `templates/spine-merge-queue.yml`; modify `skills/setup-spine/SKILL.md`, `skills/migrate-linear-tracking/SKILL.md`, and `references/migrate-retrofit.md`.

**Interfaces:** The workflow runs `python3 .github/scripts/validate-spine.py` on `pull_request` and `merge_group`, with explicit base and head SHAs. Setup copies both templates to `.github/scripts/validate-spine.py` and `.github/workflows/spine-merge-queue.yml`. Migration lists exact create/replace diffs as independent approvals.

- [x] Add a workflow whose `merge_group` job validates the merge result against the queue predecessor, and whose PR job gives early feedback. Inspect event SHAs against GitHub's documented payloads before committing.
- [x] Update setup to install both files with ratification, describe the bootstrap PR and check branch-rule activation, and report inactive serialization until verified. Update migration to propose exact gate installation or replacement, preserving custom workflows pending approval.
- [x] Verify path references and workflow YAML parse; commit these files.

### Task 3: Fresh allocation and serialized completion

**Files:** Modify `skills/amend-spine/SKILL.md`, `templates/spine-section.linear.md`, `references/fundamentals.md`, `skills/orient-spine/SKILL.md`, and retirement instructions in `skills/migrate-linear-tracking/SKILL.md`.

**Interfaces:** `amend-spine` selects the PR host remote, fetches default, creates an isolated branch from its tip, allocates there, opens a PR, and waits for queue merge. A changed base triggers semantic reapplication and reallocation. Retirement resumes only after the merged log entry exists.

- [x] Replace the direct-push instructions with exact freshness, clean-file, PR, queue, and stale-base recovery steps. State how to preserve only semantic inputs and exclude unrelated files.
- [x] Align the tracker contract, fundamentals, orientation warning, and migration retirement checkpoint with the queued flow.
- [x] Check that spec approval and retirement cannot continue before merge; commit the instruction changes.

### Task 4: README and verification

**Files:** Modify `README.md`; create `tests/spine-serialization-scenarios.md`.

- [x] Document consuming-repo branch rules and the queue's required check, including bootstrap and inactive state. Update affected README acceptance cases.
- [x] Write scratch-repo scenarios for two amendments proposing the same ID, stale versions, split files, and retirement waiting for merge. Run local validator tests, `git diff --check`, check paths, and parse changed JSON/YAML.
- [x] Report live GitHub merge-queue verification as pending unless actually exercised; commit documentation and checks.
