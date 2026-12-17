# Contract upgrade map: validation record

This file records the checks behind the contract upgrade map (issue #25: `references/contract-upgrade.md`, `scripts/contract_upgrade.py`, and migration's contract-text route) for release 0.12.0. "The spec" is that change's design spec, and "the plan" its implementation plan; neither is in this repository at this commit. Each entry says what ran, in which agent, and what it showed; a check that did not run is listed as not run, with its reason and what it still needs.

All checks below ran on 2026-12-11 at commit `38a0512` with the release edits of the commit that added this file applied on top (the four version fields, the version string in `tests/test_promotion_path_contract.py`, and the changelog entry). They ran in a Claude Code session, with Python 3.12.10, except one run of the suite with Python 3.10.17. None sent a request to Linear, GitHub, or any network host.

After a review of the whole branch, its fixes were made and some checks ran again on 2026-12-14 at commit `33e9d98`, in a Claude Code session with Python 3.12.10, and the suite also with Python 3.10.17: the static checks, both commands by hand, and item 19's set step. Where an entry below gives two dates, the 2026-12-14 numbers are those of the branch as left; every other entry is from 2026-12-11 and was not run again. The scratch repositories and the scratch copies of the plugin were made in a scratch directory outside this repository; a scratch copy is a plain export of the commit (`git archive HEAD`), not a git work tree.

On 2026-12-16 `main` was merged into this branch. It had moved to 0.11.2 with a change to `templates/validate-spine.py`, which is not a contract template; 0.12.0 is still the next minor version. After the merge the suite ran again with Python 3.12.10 and with Python 3.10.17 (892 tests, OK on each), `record-wordings` recorded 0 new wordings and the list still holds 230. No other check below was repeated.

On 2026-12-17 `main` was merged again. It had moved to 0.11.3, which rewords the "Reconcile the Deviations section" block of `templates/issue-tracker.linear.md` (its "Frozen-region check" bullet). `record-wordings` recorded that one new wording, so the list holds 231, and a second run recorded 0. `diff` on the 0.9.0 and 0.10.0 fixtures reports the block as `differs` with a `known` wording. The suite ran again with Python 3.12.10 and with Python 3.10.17 (899 tests, OK on each). No other check below was repeated, and counts below that name 230 wordings predate this merge.

Later on 2026-12-17 `main` was merged a third time. It had moved to 0.11.4 with a change to `templates/validate-spine.py`, which is not a contract template. `record-wordings` recorded 0 new wordings and the list still holds 231. The suite ran again with Python 3.12.10 and with Python 3.10.17 (903 tests, OK on each). No other check below was repeated.

## Version

- `origin/main` reads 0.11.1 in both plugin manifests and in `CHANGELOG.md`; it is this branch's merge base. The release is the next minor version, 0.12.0.
- The test `test_manifests_parse_and_read_the_release_version` failed once its expected version read `0.12.0` and the manifests still read `0.11.1`, and passed once `.claude-plugin/plugin.json`, `.codex-plugin/plugin.json` and both version fields of `.claude-plugin/marketplace.json` read `0.12.0`.

## Static checks

- `python3 -m unittest discover -s tests`: on 2026-12-11, 872 tests, `OK`; on 2026-12-14, 888 tests, `OK`; each with Python 3.12.10 and with Python 3.10.17.
- `git diff --check origin/main...HEAD`: no output, exit 0, on 2026-12-11 and on 2026-12-14.
- `python3 -m json.tool` on `.claude-plugin/plugin.json`, `.claude-plugin/marketplace.json`, `.codex-plugin/plugin.json` and `.agents/plugins/marketplace.json`: each parsed.
- `python3 scripts/contract_upgrade.py record-wordings`: "0 new wordings recorded in scripts/known-wordings.txt"; `git status --short scripts/known-wordings.txt` printed nothing. Same result on 2026-12-14.
- Known wordings: `scripts/known-wordings.txt` holds 230 wordings, one per line. Counted as its lines: 230, each a 64-character hexadecimal hash, with no blank or comment line. Same count on 2026-12-14.

## Both commands by hand (plan Task 13, step 4)

Run in Claude Code, from a scratch copy of the plugin, on `tests/fixtures/contracts/0.8.0.md` copied to `docs/agents/issue-tracker.md` in a scratch directory.

- `diff` exited 0 and reported 40 differences: 13 absent units (one of them the `## Promotion path` section) and 27 blocks that differ in a known wording.
- Three ids were picked, each of a kind `apply` writes itself: `wil-an-existing-ac85` (an absent block, `Where issues live / An existing issue keeps its project`), `wc-repo-links-52ab` (a block in a known older wording, `Working conventions (every session) / Repo links outlive branches`) and `rd-under-a-7130` (an absent paragraph, `Recording deviations / "Under a cross-repository parent, a deviation found"`). The one absent section, `## Promotion path`, holds value lines and a configured block, which `apply` leaves to the agent, so it was not picked.
- `apply` exited 0 and printed `{"written": ["wil-an-existing-ac85", "wc-repo-links-52ab", "rd-under-a-7130"], "agent": [], "placeholders": []}`. The file's changes were the two added blocks and the one rewritten block, nothing else.
- `diff` again exited 0 and reported 37 differences: the three ids were gone, and the other 37 were identical, field for field, to the first run.
- `apply` with an id already written exited 3 ("ids no longer resolve ... nothing written, run diff again"), and the file was byte for byte unchanged.
- Run again on 2026-12-14 from a scratch copy of the branch as left, with the same three ids: every number and output above was the same.

## Codex (the spec's "Open before building", item 1; plan Task 13, step 5)

- **Not run.** Checking it with the plugin installed means installing this unreleased branch into your human partner's own Codex setup, which this run was not asked to change.
- **Still to run:** from a Codex session with this release installed, repeat the step above, reaching the script as the skill does (`python3 <plugin>/scripts/contract_upgrade.py`).

## Acceptance scenarios 19 and 41 (plan Task 13, step 6)

Run in Claude Code, by hand. The session's installed plugin is the released one, not this branch, so no slash command and no installed skill was run. Instead, in a scratch git repository, the contract-text steps of the scratch copy's `skills/migrate-linear-tracking/SKILL.md` were followed by hand: Inventory's `diff`, the Confirm lines it says to write, and Execute's `apply`, then the claims of `tests/README.md` items 19 and 41 that concern contract text were checked. Neither item was run through `/migrate-linear-tracking` itself.

### Item 19

The contract: `tests/fixtures/contracts/0.8.0.md`, edited and committed in the scratch repository before the run. It rewords one ordinary block locally (`Referencing and reading issues / "External pull requests are not a"`) and one member of three sets (`Working conventions (every session) / Branches carry the identifier`); adds a paragraph of its own under `## Triage labels`; lacks `## Publishing specs (to-spec)`; and replaces the two markers with a hand-rolled `## Wayfinding operations` section, which reads closure from the state type, and a hand-rolled `## Spine` section, which lacks the merge-gate wording, the `for this repository` phrases and clause 20. As a 0.8.0 contract it also lacks blocks and holds older template wordings.

`diff` exited 0 and reported 35 differences: 14 absent units (two of them the sections `## Publishing specs (to-spec)` and `## Promotion path`), 19 blocks in a known older wording, and 2 in unknown wording. Each carried the installed and the template text, from which the Confirm lines showed each exact diff.

Simulated Confirm answers: approve target repository text, folder project text and cross-repository text; decline to-spec binding and promotion path text; keep both local wordings; decline the three Spine insertions. Completion scope text was not offered: its condition, an absent `## Completion scope and release stages`, does not hold. `apply` with the 25 ids those approvals cover exited 0, wrote 24 and left `wil-shared-with-5708` (a value line) under `agent`, with no placeholder; that line was then written by hand under the Project line.

- **Proposes each block the contract lacks or holds in an older template wording, each with its exact diff, by the default rule:** checked. Every absent unit and every known older wording was reported, with both texts.
- **Groups each feature set on one line:** checked by hand. Each difference's `rows` names the sets it belongs to, so the Confirm lines group them from `diff`'s output alone; a block of several sets named its other sets, and the member in unknown wording was listed apart on each of its set lines. Promotion path text's condition needs the team's branch rules from a live workspace; it was presented and declined.
- **Shows a block in a wording no template had beside the template's text, defaulting to keep:** checked. Both locally reworded blocks were reported as `differs` with wording `unknown` and both texts; the set member also carried the cross-repository phrase it lacks. Both were kept and were unchanged after `apply`.
- **Shows nothing for text the contract added:** checked. The added paragraph appeared in no difference and was unchanged after `apply`.
- **Leaves a hand-rolled Wayfinding operations section alone:** checked. `diff` reported nothing in it, and it was byte for byte unchanged after `apply`. The flag for its closure reading is a Confirm line composed by hand from the map, not script output.
- **In a hand-rolled Spine section offers only the insertions `references/contract-upgrade.md` lists, each on its own line:** partly checked. `diff` reported nothing in the section, and it was byte for byte unchanged after `apply`. The three insertions were composed by hand from the reference and declined; that a session offers those and nothing else is how the skill reads, not something a script showed.
- **Declining each preserves it, and declining the to-spec section reports `SYNC-TODO: to-spec binding not installed`:** checked for contract text. After `apply`, `## Publishing specs (to-spec)` and `## Promotion path` were still absent, the two local wordings and the six blocks only promotion path text covers were unchanged, and a second `diff` reported exactly those 10 units again, each identical, field for field, to the first run. The `git diff` of the run touched only approved units. The report line for the to-spec decline comes from the map's row for that set, which carries the literal; the line was written by hand.
#### Item 19's set step again, under the Condition rule (2026-12-14)

The run above predates the rule that a feature set is a manifest line only while its Condition holds, and that a set not proposed leaves no decline literal and its blocks become ordinary units under the default rule unless another proposed set lists them (`references/contract-upgrade.md`, the feature set kind). It presented promotion path text without a live workspace to test its Condition. The set step was redone in a new scratch repository, from a scratch copy of the branch as left, on the same contract.

`diff` exited 0 and reported the same 35 differences. The Conditions, read from the map: target repository text, folder project text and cross-repository text hold, since members are absent or differ; to-spec binding holds, since its section is absent; completion scope text does not hold, since its section is present; promotion path text was taken as not holding, simulating branch rules with no branch-specific merge rule and no request for it.

- **A set whose Condition does not hold is not presented:** completion scope text and promotion path text got no manifest line and no decline literal.
- **Its blocks are ordinary units:** the six blocks only promotion path text lists (`Repo links outlive branches` and five Completion scope and release stages blocks, all in a known older wording) each became a manifest line of its own under the default rule. Every other block those two sets list is also listed by a proposed set and went with it.
- Simulated answers: approve the three text sets and the six ordinary units; decline to-spec binding; keep both local wordings. `apply` with the 31 ids those approvals cover exited 0, wrote 30 and left `wil-shared-with-5708` (a value line) under `agent`, with no placeholder.
- A second `diff` reported 5 units, each identical, field for field, to the first run: `## Publishing specs (to-spec)`, `## Promotion path` (absence is valid, and cross-repository text never adds it), the two local wordings, and the value line left to the agent. The added paragraph and both hand-rolled sections were unchanged.
- The report literal for the to-spec decline comes from the map's row; no literal is reported for the two sets not proposed.

- **Not run:** the slash command itself; the `AGENTS.md` pointer and its second-run and malformed-marker checks; unrelated `AGENTS.md` text and its spine block under acceptance; and the items that are not contract text (contract values, provisioning, backfill, the status Action, folder files), which need a live Linear workspace or were not exercised.

### Item 41

In a second scratch copy of the plugin, the prose of one ordinary block of `templates/issue-tracker.linear.md` was reworded: `Referencing and reading issues / "External pull requests are not a"`, "here" becoming "in this repository". `python3 scripts/contract_upgrade.py record-wordings` printed "1 new wordings recorded in scripts/known-wordings.txt"; the list went from 230 to 231 lines.

The item's contract: one current before the change, rendered from the unchanged template with the test suite's values (the suite's `CURRENT`), on which the unchanged copy's `diff` reported nothing. When this run was made, the item named "a contract rendered before the change", so the run also used the newest fixture, `tests/fixtures/contracts/0.10.0.md`, an older contract. On that fixture the item's "nothing else" could not hold, and the item was reworded after this run to name a contract current before the change, one on which `diff` reported nothing.

- **The manifest proposes that one block as an update, with its exact diff:** checked. `diff` from the changed copy reported the block as `differs` with wording `known`, with both texts.
- **And nothing else from the contract text:** checked. That block was the only difference.
- **Approve it and `git diff` shows only that block changed:** checked. `apply` with the block's id exited 0, printed `{"written": [...one id...], "agent": [], "placeholders": []}`, and `git diff` showed that one line replaced and nothing else.
- **The older contract (the 0.10.0 fixture):** `diff` from the changed copy reported the reworded block as `differs` with wording `known`, and also the 20 differences the fixture already had against the unchanged template (the 0.11.0 cross-repository text and the renamed markers), identical, field for field, before and after the change; the reworded block was the only new one. `apply` with its id exited 0, and `git diff` showed that one line replaced and nothing else.
- **Not run:** the slash command itself, and Codex.

## A contract that took the cross-repository set under 0.11.0 (the spec's "Open before building", item 2; plan Task 13, step 7)

- **Not checked.** Your human partner has not said to use a real contract for this release.
- **Still to run:** with such a contract and your human partner's go-ahead, run `diff` on a copy and compare it with the spec's "Existing repositories"; write nothing there.

## Not run, and what each still needs

- **The other agent:** every check above from a Codex session, with this release installed.
- **The slash command:** items 19 and 41 through `/migrate-linear-tracking`, with this release installed in Claude Code.
- **A live Linear workspace:** the rest of a migration run around the contract text (project and team values, provisioning, backfill, the promotion path's condition and the status Action).
- **`AGENTS.md`:** item 19's pointer, second-run and malformed-marker checks.
- **A real contract:** the spec's "Open before building", item 2.
