# Automated PR review implementation plan

**Goal:** Carry required Actions reviews through the existing tracking lifecycle.

**Architecture:** Conditional plugin reference, lifecycle pointer, contract completion section, targeted migration edit. No new skill or runtime service; package registration and unreleased 0.6.0 versions stay unchanged.

## Tasks

- [x] Run five baseline instruction fixtures against the current lifecycle. Record specified behavior and missing review discovery, revision matching, feedback reading, and repeat-review steps.
- [x] Add `references/pr-review.md`; wire submission, resume and finish in `skills/linear-tracking/SKILL.md`; add the invariant to `references/fundamentals.md`.
- [x] Add the contract's PR review section and setup policy-preservation instruction. Add independent migration proposals in the retrofit reference and migration skill.
- [x] Extend README acceptance and lifecycle scenarios. Simulate current-head, feedback, trigger, wait, exemption and integration cases; apply fresh rendering and accepted/declined/repeated migration edits in scratch files.
- [x] Check references, template tokens/markers, JSON/YAML, Claude plugin validation and whitespace. Record actual checks and live limitations, review diff, commit and update the existing lifecycle PR.
