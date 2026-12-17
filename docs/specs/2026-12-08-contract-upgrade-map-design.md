# Tracker Contract Upgrade Map

**Date:** 2026-12-08
**Status:** Approved for planning (your human partner, 2026-12-10). Written from a design interview with your human partner (2026-11-29 to 2026-12-08, seven rounds), which followed an architecture review of this repository. Revised on 2026-12-09 after the cross-repository parents spec, plan and implementation merged (#21, #22, #23; plugin 0.11.0): the order of work changed, a sixth feature set joined the map, and decisions 31 to 33 were added. Your human partner confirmed those on 2026-12-10 and settled every item then open (decisions 34 to 37, and the amendments listed under "Open before building"). An independent read of the whole spec on 2026-12-10 corrected cited facts and unclear wording, and raised one question, which your human partner answered the same day (decision 38). Checked against `origin/main` at `2d09d94` (plugin 0.11.0). After approval, on the same day, the plugin was renamed to bubblemech-spine (`c589ab6`): the acceptance scenarios moved to `tests/README.md` and the reference material to `docs/guide.md`. The paths and line numbers cited here were brought up to that commit and one bullet was added under "Existing repositories"; no decision changed.

This spec replaces the hand-kept list that tells `migrate-linear-tracking` how to bring an installed, already-conformant tracker contract up to the current template. The list becomes a rule (compare the installed contract with the template, block by block, and propose every difference), a small table of exceptions (the map), and a plugin-side script that does the comparing. Nothing changes for a repository until it runs migration and a person approves each edit.

## Problem

**The upgrade route is a list that restates the template, kept by hand in five places.** `references/migrate-retrofit.md` Detection (lines 10 to 47) names, in prose, each piece of `templates/issue-tracker.linear.md` that migration proposes to an already-conformant contract. The same list is mirrored in the migration skill's `edits` family (`skills/migrate-linear-tracking/SKILL.md:52`), in its Confirm literals (lines 90, 91 and 96), in acceptance item 19 (`tests/README.md:44`), and in tests that pin the prose phrase by phrase. A template edit is complete only when every mirror is edited too, and nothing checks that.

**Template edits ship without a route.** Of the 22 commits that changed the contract template up to 0.9.0, 7 also touched the retrofit reference. `f33f81f` added the "Repo links outlive branches" bullet with no route; `69ec8e5` changed template text with no route. Tabulated at 0.9.0, the template had 62 routable pieces, and 30 of them had no route for some or all of their text once their section was installed. An installed contract keeps the old wording of those pieces forever, and the repository's sessions follow it.

**Routes work below the bullet, and ask for wordings the template never had.** One bullet, Status flow, sits in six routes (lines 19, 27, 29, 35, 39 and 43), each approving its own clauses. The to-spec route says "with the section declined, propose those bullets without them" (`references/migrate-retrofit.md:29`), which asks the agent to compose a bullet that no template revision ever contained. 0.10.0 added two more sets that work below the block: the target repository set offers its Spine phrases "as insertions so the rest of the section stays as it is" (line 15), and each edit of the folder project set is "an insertion or a sentence-level replacement", with "each set's clauses subject to its own approval" (line 17). 0.11.0 added a third, the cross-repository text (lines 19 to 23): twenty clauses, each found by a fixed phrase, each placed "against the installed wording as its own diff", installable in part, with three report lines.

**A plugin version does not identify a contract.** Two different templates shipped at 0.6.0 and two at 0.7.0, and any edit can be declined. The lifecycle skill's label "(0.6.0 and earlier)" (`skills/linear-tracking/SKILL.md:44`) is therefore not a test a session can apply; 0.11.0 added a second such label, "a contract from 0.6.0 or earlier" (`references/migrate-retrofit.md:20`).

**The contract has two machine readers and no test that an older contract still parses.** `parse_contract` in `templates/status_action.py` and `entry_branch` in `templates/validate-spine.py` read installed contracts of every generation. All twelve historical generations parse to a one-row path today; that was checked once, by hand.

**The cost grows with every feature.** Each new section adds a route, a mirror in each of the five places, and a decline literal. The route's interface (what a template author must know and keep in step) is as large as the template itself.

## What this was checked against

- **Every template revision.** 24 commits of `templates/issue-tracker.linear.md`, 9 of `templates/spine-section.linear.md`, 6 of `templates/wayfinding-section.linear.md`. At 0.11.0 the contract template is 113 blocks. Across the contract template's history up to 0.9.0 no labelled piece was ever renamed, moved, split, merged or removed.
- **A throwaway prototype** of the block splitter, the differ and the known-wordings list (not shipped; kept outside the repository). Against scripted renders of older templates: approving every proposal reproduces a fresh render byte for byte; no wrong pairing in 11 older generations; 6 of 254 proposals split one edit into a delete plus an insert, all before 0.6.0, and all removed by the replaced-run rule (decision 7); pairing thresholds from 0.3 to 0.5 give identical proposals on the three target generations. Those runs predate decision 7's two pairing rules; the later check of the 0.4 threshold is under "Limits of that evidence".
- **Real installed contracts**, read-only, with your human partner's approval: eleven contract versions in six repositories. Re-run against the 0.11.0 templates, at the pairing threshold of 0.4 with decision 7's two pairing rules:

  | Contract | Blocks | Known wording (current + older) | Unknown | First manifest, raw | With one confirmation for older wordings |
  |---|---|---|---|---|---|
  | A, conformant | 98 | 84 (59 + 25) | 14 | 38 | 14 |
  | B, conformant | 50 | 49 (32 + 17) | 1 | 35 | 20 |
  | C, merged from a hand-rolled file | 71 | 49 (30 + 19) | 22 | 39 | 24 |

  Every block that came from the template is a known wording on the two conformant contracts (84 of 84, 49 of 49). Every unknown block is a real local change: local sections, a repository's own triage list, a local PR review bullet, and one or two edited template bullets per contract. On contract C two of those edited bullets, `Reconcile the Deviations section` and the Spine section's `Amend only at events`, are members of feature sets; decision 32 is written for that case. Four other contracts are fully hand-rolled and hold no known wording, which agrees with today's conformance test. No contract used CRLF line endings or had been reflowed.
- **Limits of that evidence.** The prototype is throwaway; the map and the feature sets were not applied in those counts, so the real manifests are shorter than the raw column; the threshold of 0.4 was checked on six pristine renders and three real contracts only, where the lowest accepted pairing scores 0.41 and the highest rejected candidate 0.27; Codex was not exercised. The test baseline is 805 tests, all passing, at `2d09d94` and again at `c589ab6`.

## Terms

- **Block:** one list item together with its nested items, one paragraph, one table, one fenced code block, or one marker comment. Headings delimit sections and are not blocks.
- **Unit:** the thing migration proposes, approves and writes. A unit is one block, or one whole section when the section is absent from the installed contract.
- **Replaced run:** adjacent installed blocks in one section that pair with no template block, standing where adjacent template blocks pair with no installed block. The two runs are one proposal (decision 7).
- **Label:** a list item's bold lead (`**Status flow**`) or, on a value line, the text before the colon (`Team`). Only a list item has a label; a paragraph that opens in bold has none. A block is named here as `<section> / <label>`, or `<section> / "<opening words>"` when it has no label.
- **Section:** a `##` or `###` heading and the blocks under it, up to the next heading. A block belongs to the section of its nearest heading. A `###` section lies inside its `##` section and is written `<## section> > <### section>`; an absent `##` section is one unit together with its `###` sections. Text before the first `##` is the section `(intro)`.
- **Feature set:** a named group of whole blocks, and usually one section, that are approved together under one manifest line.
- **Value line:** a block whose text is written from repository values (the lines carrying a `{{PLACEHOLDER}}` in the template, and the lines setup fills without one).
- **Configured block:** a block that setup or migration writes from repository choices without a placeholder (the Triage labels override list, the Stage mapping table, the Promotion path table).
- **Known wording:** a text that some revision of the contract template or of the two section templates contained for a block, compared as normalised text (decision 8).
- **Local customization:** an installed block whose wording is not a known wording.
- **Template-origin:** said of an installed Spine or Wayfinding operations section that started from this plugin's section template. A section that did not is **hand-rolled**. The test: the section's opening block is a known wording, or it begins with the current section template's first sentence. Today's reference states this for the Wayfinding section only, by first sentence (`references/migrate-retrofit.md:27`), and gives the Spine section no test.
- **Conformant:** an installed contract that carries the template's structure, by today's test (`references/migrate-retrofit.md:10`). The other lane is the hand-rolled merge.
- **The default rule:** decision 1. **The map:** the table of exceptions to it (decision 2).

## Decisions

### Scope and shape

1. **A template unit nobody listed is proposed by default.** Migration compares the installed contract with the current template and proposes every unit that is absent or that differs, each as its own manifest line with an exact diff. A template author who adds or rewords a block has to do nothing for it to reach existing contracts.

2. **The map holds only what comparing two texts cannot know.** Its row kinds: feature set, a unit or section with a decline literal, value line, configured block, absence is valid, never rewrite, flagged, and runtime guard. Its rows at 0.11.0 are listed under "The map" below.

3. **Scope is tracker contract text in the conformant lane.** That includes an installed Spine or Wayfinding operations section when it is template-origin. Unchanged: the hand-rolled merge lane and its skeleton, the three always-flagged merges, the rule that a hand-rolled Wayfinding section is never rewritten, and every item that is not contract text (status Action install and file compares, landing order, provisioning, backfill, folder files, the `AGENTS.md` blocks). The `linear-graphql.md` refresh is not part of this design.

4. **The contract carries no generation stamp.** Structure and wording are the only evidence of what a contract holds. A stamp would be untrue after the first declined edit, and readers would start branching on it.

5. **A declined update is not remembered.** It is proposed again at the next migration. Nothing is written into the contract to mark a decline.

### Units and comparison

6. **A unit is one block.** A list item travels with its nested items. An absent section is one unit, proposed whole and inserted at the template's position: before the next template section the contract already has.

7. **Blocks pair by label, then by alignment within their section.** A labelled block pairs with the block of the same label in the same section. Unlabelled blocks, and labelled ones whose label has no partner, pair by text similarity in document order, with a pairing threshold of 0.4. Similarity is measured on a block's words without its list marker, and the items of a configured block (decision 14) are left out of pairing on both sides. A run of adjacent blocks that the template replaced with another run is one "replaced run" proposal, never a deletion plus an insertion. Giving an existing unlabelled bullet a label therefore reads as one changed block.

8. **Comparison is on normalised text.** Line endings, trailing whitespace, runs of whitespace (so hard wrapping), list markers and ordinals, and table padding are normalised before two blocks are compared or hashed. Curly quotes and a formatter's escapes are not normalised and read as a difference. A block that is not approved stays byte for byte as installed.

9. **Block order is never compared.** A contract whose blocks were reordered inside a section is not proposed for anything on that account.

### What a difference means

10. **The plugin ships a list of known wordings.** `scripts/known-wordings.txt` is a flat, append-only list of SHA-256 hashes: one for every wording that any revision of the contract template or of the two section templates had for a block, hashed as normalised text. It stores no wording text. Value lines are excluded, because they are never compared. Generated from history at 0.11.0 the list holds 233 hashes.

11. **The default answer follows from the wording.**

    | Installed block | Template | Proposal | Default |
    |---|---|---|---|
    | Absent | Has it | Add, at the template's position | Add |
    | Known older wording | Differs | Update to the current wording. All such lines sit under one confirmation, and each can be excluded by id. | Update |
    | Unknown wording, pairs with a template block | Differs | One line showing both texts, labelled a local customization | Keep |
    | Known wording, no template partner | Dropped it | Remove, as its own line | Remove |
    | Unknown wording, no template partner | Never had it | None. A local addition is never proposed for anything. | (not shown) |

12. **A block both locally edited and changed by the template is one proposal showing both texts, default keep.** The script cannot tell this case from a local edit of the current wording, because it stores no text, so every unknown wording that pairs with a template block is shown this way. The agent may offer a hand merge of the two texts as a separately approved exact diff. An approved hand merge is itself an unknown wording at the next migration and is shown again.

### The map's rows

13. **A value line is reported only as present or absent.** The script compares against the unrendered template and never fills, reads or checks a repository value; it takes no Linear, network or inventory input. Values stay with the agent, from the migration skill's contract values table, and the agent writes value lines as it does today (the project-line rewrite, the Team line rewrite, the `Also works issues from` and `Repository property` lines). A value-line row is marked machine-read when `parse_contract` or `entry_branch` reads its label.

14. **A configured block is reported only as present or absent, and never proposed for rewrite.** This covers the Triage labels override list, the Stage mapping table and the Promotion path table.

15. **A feature set groups whole blocks, never sentences.** Each set's members are listed by block under "Feature sets" below. The rule "with the section declined, propose those bullets without them" (`references/migrate-retrofit.md:29`) goes, and with it every instruction to keep one set's clauses apart inside a bullet. No wording is composed that the template never had: a composed wording would be an unknown wording at the next migration and would stop updating.

16. **A block that two sets share updates as a whole when any approved line covers it.** The line may be a set that lists the block, or the block's own line. The manifest line names the other sets the block belongs to. "A contract never carries part of the set" becomes "an approved set writes every block it lists". This is sound because the template's current wording of a block is written to be valid for every configuration: with a section absent, with release tracking off, with a one-row path. Two limits apply: a member whose section is absent is not written (decision 17), and a member in unknown wording is not written under a set's approval (decision 32).

17. **A set writes a listed block only where the block's section is installed or approved in the same run.** A listed block whose section is absent arrives with that section. This keeps today's "wherever the installed text differs" and stops a set from planting a lone bullet under a heading the contract does not have.

18. **A decline leaves a named `SYNC-TODO:` only where a map row carries one.** Those rows are the feature sets, the PR review section, the Status flow repair sentence and the Spine merge-gate wording. A declined set still reports its literal while a block of its own is missing or differs. Any other declined unit keeps its text and leaves nothing in the report.

19. **A decline literal may name a phrase.** The literal is then reported only when the declined block lacks that phrase. The Status flow row uses this for the repair sentence; the Spine row uses it for the merge-gate wording.

20. **Runtime-guard rows are an index, not behaviour.** Each quotes the lifecycle skill sentence that protects a session working from a contract that lacks, or kept an older wording of, a unit. A test checks that each quoted phrase exists in `skills/linear-tracking/SKILL.md`. The guards themselves, and every absence default, stay word for word.

### The script

21. **A plugin-side script compares; the agent approves and words.** `scripts/contract_upgrade.py` lives in a new top-level `scripts/` directory for tools that run from the plugin and are never installed into a consuming repository. `templates/` keeps meaning "rendered or copied into consuming repositories". The script needs Python 3.10 or later and the standard library only, the floor `templates/status_action.py` already has. Both packages ship the whole repository, and migration already runs `python3 <plugin>/templates/status_action.py --render-workflow`, so the script is reachable from both agents.

22. **The script has two commands for migration.** `diff` prints the differences and writes nothing. `apply` takes approved ids and writes those units into the contract; it refuses, writing nothing, when an approved id no longer resolves, which is the case once that block's installed text or its template text has changed since the diff. The shapes are under "Behavior" below.

23. **The map is one Markdown table, and the only copy.** It lives in `references/contract-upgrade.md`, with each set's member list beside it. The agent reads both; the script and the tests parse both. No second list of sets, members, literals or value lines exists anywhere else. Decisions 31 and 33 make one exception, for what the audit reads: the cross-repository set's fixed phrases and its three report lines stay in `references/cross-repo.md`, and the migration skill's Report keeps those three lines.

24. **The script runs at Inventory and at Execute.** `diff` runs during Inventory. Confirm shows one manifest line per difference, with a feature set as one line. `apply` runs at Execute step 2 with the approved ids. The agent still writes value lines and the hand-rolled merge.

### Documents

25. **`references/contract-upgrade.md` is new and holds the block grammar, the default rule and the map.** `references/migrate-retrofit.md` shrinks to the hand-rolled lane: detection, the conformance test, the merge skeleton, the flagged merges, provisioning and backfill. The migration skill's `edits` family list, its Confirm literals and acceptance item 19 become pointers to the new reference.

26. **The lifecycle skill loses one label and nothing else.** "(0.6.0 and earlier)" is removed from `skills/linear-tracking/SKILL.md:44`, and the sentence states its test as the absence of the section. "Whatever the contract's version" stays: a test finds the paragraph by those words, and the cross-repository parents spec cites it.

27. **The acceptance list gains one scenario.** The list is `tests/README.md`; it was in the README when this was decided. Item 19 is reworded to the default rule. A new scenario is appended: reword one template block, migrate a contract rendered before the change, and see that one edit proposed and nothing else. The file table, now "Repository layout" in `docs/guide.md`, gains the new reference and the script.

### Rollout

28. **Two changes, the narrow one first.** They are described under "Rollout" below. The narrow change is plugin 0.11.1. The redesign is the next minor release when it lands.

29. **This design replaces approval by clause, which decision 19 of the cross-repository parents spec introduced and 0.11.0 shipped.** The interview settled this while that spec was still an open pull request, and planned its implementation after the redesign; it was implemented first. The redesign therefore changes shipped behaviour for that one set. See decisions 31 to 33 and "Relation to the cross-repository parents spec".

30. **Tests are replaced, not layered.** The tests that pin today's prose list are removed in the same change that removes the prose. They are named under "Testing".

### After 0.11.0

31. **The cross-repository text set is one map row, approved whole and written as whole blocks.** Its members are listed by block under "Feature sets". Its table of fixed phrases stays where the audit reads it, in `references/cross-repo.md`, "The edit set's clauses", with each clause naming its block; the map row's vocabulary cell points at that table, so the phrases keep one copy. Execute no longer applies the set "clause by clause, each as its own diff against the installed wording". Detection by the opening words `**Tickets that land in another repository.**` is no longer needed by migration, which reads the set's state from `diff`; the audit keeps it.

32. **Approving a set never overwrites a local customization.** A member block in unknown wording is listed apart on the set's manifest line, with both texts, and is written only when its own id is approved or a hand merge is approved (decision 12). This holds for all six sets. It keeps the promise that a person's wording survives unless that person approves its replacement, which today's sentence-level edits keep by composing, and which whole-block writes would otherwise break.

33. **The cross-repository set keeps its three report lines, with triggers stated by block.** `SYNC-TODO: cross-repository text not installed` when the set is declined. `SYNC-TODO: cross-repository text incomplete (<section> not installed)` when decision 17 leaves a member out because its section is absent; as today, never for the paragraph under `Also merged on this team` in a contract without `## Promotion path`, and never for the Spine bullet in a contract without a Spine section. `SYNC-TODO: cross-repository text incomplete (<clause> not placed)` once for each fixed phrase missing from a member that decision 32 left in local wording. The audit's `Cross-repository text / contract` row is unchanged and agrees with these lines. For the other five sets a member left in local wording is named in the report as a plain line; they gain no new literal.

### Settled from the open items (2026-12-10)

34. **The Spine merge-gate wording arrives with any approved set that lists its block.** The wording sits in `Spine / Amend only at events`, which the promotion path, target repository and cross-repository sets list. That block updates whole (decision 16), so the merge-gate wording can be declined on its own only when none of those sets is approved, and each such set's manifest line says that it brings the merge-gate wording. Today the wording is approved or declined separately (`skills/migrate-linear-tracking/SKILL.md:95`); keeping that would need a bullet no template revision had (decision 15).

35. **The merge-gate literal is reported by phrase.** `SYNC-TODO: spine merge-gate guidance not upgraded` is reported when the block's update is declined and the block lacks `only on GitHub Enterprise`. That phrase is in every revision of the section template from `4e6a80f` on and in none of the five before it. Four of those five have no merge-gate text at all, so the line now covers them too; today's prose test ("still requires a queue on every GitHub plan") says nothing about them.

36. **One template-origin test serves both sections.** It is stated under "Terms". For the Wayfinding operations section it restates today's first-sentence rule (`references/migrate-retrofit.md:27`). For the Spine section it is new: today's references give that section no test. A section that fails it is hand-rolled and never rewritten; decision 38 says what is still offered in a hand-rolled Spine section.

37. **A label names one block in a section.** A test fails when a current template holds two blocks with one label in one section. In an installed contract the first such block pairs by label and any other is a local addition, never proposed for anything. No revision of the three templates has the case, and none of the three real contracts does. The Promotion path section's value lines and the paragraphs that open with the same words in bold are not that case: a paragraph has no label.

38. **A hand-rolled Spine section keeps today's insertions.** In a conformant contract whose Spine section fails the template-origin test, the script writes nothing in that section. The agent still offers what migration offers there today: the merge-gate wording (`skills/migrate-linear-tracking/SKILL.md:61`), the two target-repository phrases (`references/migrate-retrofit.md:15`) and clause 20 of the cross-repository set. Each is an insertion, shown as an exact diff and approved on its own, as decision 32 does for a member in local wording. The merge-gate literal and the sets' report lines follow the phrase, as today, so the audit's rows still agree. A template-origin section is unaffected and takes whole blocks (decisions 34 and 35). Raised by the read of 2026-12-10 and answered the same day.

## The map

One table in `references/contract-upgrade.md`. Columns: row kind; section; block (or set name); condition; decline literal; phrase; vocabulary; note. Rows at 0.11.0:

| Kind | Rows |
|---|---|
| Feature set (6) | promotion path text; completion scope text; to-spec binding; target repository text; folder project text; cross-repository text. Members below. |
| Unit or section with a decline literal (3) | `## PR review` (`SYNC-TODO: PR review contract guidance not upgraded`). `Working conventions (every session) / Status flow` (`SYNC-TODO: status flow repair sentence not installed`, phrase `Status repaired to`). `Spine / Amend only at events` in a template-origin Spine section, for its merge-gate wording (`SYNC-TODO: spine merge-gate guidance not upgraded`, phrase `only on GitHub Enterprise`). |
| Value line (15; machine-read marked *) | `Where issues live`: Team*, Project*, Shared with other repositories*, Also works issues from, GitHub integration installed*, Repository property. `Promotion path`: Status driver*, Also merged on this team*, Role statuses*, Secret store*, Release record* (written only on a multi-row path; the template shows it only inside its fenced multi-row example). `Completion scope and release stages`: Release tracking*. `Completion scope and release stages > Stage mapping`: Scope label*, Release owner, Production authorization. |
| Configured block (3) | The Triage labels override list (`- (no overrides)` in the template); the Stage mapping table*; the Promotion path table*. |
| Absence is valid (3) | `## Promotion path` (a contract without it has a one-row path; proposed only through its set, or when a renamed role status, a completed state other than Done, or a secret store other than `repository` needs a line). The `WAYFINDING-SECTION` and `SPINE-SECTION` markers (absent when the section each stands for is installed; the Spine marker is still proposed when the contract has neither). |
| Never rewrite (2) | A hand-rolled Wayfinding operations section; a hand-rolled Spine section (the agent's insertions under decision 38 apart). |
| Flagged (1) | A hand-rolled Wayfinding section that reads closure from the state type alone: reported for a person, never approved as a write. |
| Runtime guard (about 8) | The lifecycle skill sentences that qualify an older contract, at `skills/linear-tracking/SKILL.md` lines 14, 32, 36, 42, 44 (three guards) and 67. |

That is about 40 rows. The interview's estimate of about 20 counted value lines and guards as groups; listed one per row, as test check 3 needs, the table is longer. Every row is one line, and a template author adds a row only for a new value line, a new feature section that other blocks depend on, or a new runtime guard.

Today's "Lifecycle text" and "Framework bindings" routes (`references/migrate-retrofit.md:25` and `:27`) need no row: their blocks are ordinary units under the default rule. The same holds for the derivation note and for every block that has no route today.

### Feature sets

Each row gives the set's condition, its literal, and its members by block. A block marked (shared) is named in another set's list too. A set that lists a section does not thereby name the blocks inside it: the section is one unit while it is absent (decision 6), and once it is installed its blocks are ordinary units, or members of whichever sets name them. A block that one set names inside another set's section is written only when that section is installed or approved in the same run (decision 17).

**Promotion path text.** One manifest line together with the multi-row `## Promotion path` section and the status Action, as today: declining either declines the line and writes no path section. Literal `SYNC-TODO: promotion path not configured`. Vocabulary: `entry branch`, `entry step`. The first six members are today's sentence list (`references/migrate-retrofit.md:39`), by block.

- `Working conventions (every session) / Status flow` (shared)
- `Working conventions (every session) / Completion` (shared)
- `Working conventions (every session) / Branches carry the identifier` (shared; it holds the blocker rule)
- `Completion scope and release stages > Entry evidence` / the table (Ready for Dev's evidence)
- `Publishing specs (to-spec) / Closing the parent` (shared)
- `Retiring specs and plans` / "Spec and plan files live" (shared; the retirement trigger)
- Added by the narrow change: `Publishing specs (to-spec) / Commit the spec file alone`; `Working conventions (every session) / Repo links outlive branches`; `Completion scope and release stages > Team settings while release tracking is on` / "Required, reported by setup" (it names no entry branch; 0.9.0 reworded it for a multi-row path)
- Also added by the narrow change, found by the vocabulary check after the interview: `Retiring specs and plans / Reconcile the Deviations section` (shared); `Spine / Amend only at events` in a template-origin Spine section (shared)
- Written exemptions: `Where issues live / Stale-copy check` names the entry branch with its own fallback and arrives only with folder project text. `Publishing specs (to-spec) / Finding and reading a spec parent` and `Recording deviations` / "Under a cross-repository parent, a deviation found" name the lead repository's entry branch, not this contract's path, and are members of cross-repository text.

**Completion scope text.** Proposed when `## Completion scope and release stages` is absent; the section arrives reading `Release tracking: off` with the unmapped table. Literal `SYNC-TODO: completion scope section not installed`. The questions about turning release tracking on, the stage mapping, the label, the owner and the per-issue opt-ins stay with the agent as today.

- The section `## Completion scope and release stages`
- `Working conventions (every session) / Status flow` (shared), `/ Completion` (shared), `/ Branches carry the identifier` (shared)
- `Publishing tickets (to-tickets) / Completion scope at publishing`
- `Retiring specs and plans` / "Spec and plan files live" (shared; the scope paragraph) and / "Create a Linear Document" (shared; the preface forms)

**to-spec binding.** The section is proposed when absent; its companions are offered only when the section is accepted or already present. Literal `SYNC-TODO: to-spec binding not installed`.

- The section `## Publishing specs (to-spec)`
- Companions: `Publishing specs (to-spec)` / "A **to-spec parent** is" (shared); `Publishing tickets (to-tickets) / Spine walk before publishing` (shared); `Recording deviations` / "While a spec's work is in flight" and / "When you knowingly depart"; `Retiring specs and plans` / "Spec and plan files live" (shared), `/ Reconcile the Deviations section` (shared), and steps 5 and 6

`Publishing tickets (to-tickets)` / "If the source is an existing Linear issue" and `Status flow` carry to-spec clauses today and are stripped of them when the section is declined. Under decision 15 they are ordinary shared blocks and update whole.

**Target repository text.** Literal `SYNC-TODO: target repository text not installed`.

- `(intro)` / "Issues for this repo live in Linear"
- `How to talk to Linear` / item 3, "Neither, or Linear unreachable mid-task"
- `Spine / Read it via orientation` and `Spine / Amend only at events` (shared), in a template-origin Spine section

**Folder project text.** Literal `SYNC-TODO: folder project text not installed`. Vocabulary: the lead `**Which project a new item goes to.**`, which `references/settings-validation.md` already reads.

- `Where issues live / Shared with other repositories` (a value line; the agent writes the value)
- `Where issues live` / "The project is this repo's home"; / "**Which project a new item goes to.**"; `/ An existing issue keeps its project`; `/ Children follow their parent` (shared); `/ New top-level work`; `/ Stale-copy check`; / "The plugin reference `references/folder-projects.md`"
- `Publishing specs (to-spec) / Create the parent issue`; / "A **to-spec parent** is" (shared); `/ Finding and reading a spec parent` (shared)
- `Publishing tickets (to-tickets)` / "If the source is an existing Linear issue" (shared)
- `Working conventions (every session) / Completion` (shared)
- `Retiring specs and plans` / "Create a Linear Document" (shared) and / "Order matters"
- In a template-origin Wayfinding operations section: `The map` / "The map is one Linear issue"; `The map` / "Find a live map by label"; `Tickets` / "Each ticket is a sub-issue of the map"

Migration still writes no folder file unless this set is approved in the same run or already installed. It reads the set's state from `diff`: installed means no member is absent.

**Cross-repository text.** Literals in decision 33. Vocabulary: the twenty fixed phrases in `references/cross-repo.md`, "The edit set's clauses" (decision 31). Nineteen blocks: the three bullets the set adds, fifteen that carry the twenty clauses, and one that only points at clause 20:

- `Publishing tickets (to-tickets) / Tickets that land in another repository`; `/ Order across repositories`; `/ PR words and the status Action's reach` (the set's own bullets)
- `Where issues live / Children follow their parent` (shared; clause 1)
- `Publishing tickets (to-tickets)` / "If the source is an existing Linear issue" (shared; clauses 2 and 3); `/ Spine walk before publishing` (shared; clause 4)
- `Publishing specs (to-spec) / Finding and reading a spec parent` (shared; clauses 5 and 6); `/ Closing the parent` (shared; clause 11)
- `Working conventions (every session) / Status flow` (shared; clause 7); `/ Completion` (shared; clauses 8 and 12); `/ Branches carry the identifier` (shared; clause 10)
- `Completion scope and release stages > Closure route` / "Release-scope issues never complete through PR events" (clause 9) and / "An implementation PR that merges" (clause 13)
- `Promotion path` / "**Also merged on this team** names" (clause 14; only where the section is installed, by decision 17)
- `Recording deviations` / "Under a cross-repository parent, a deviation found" (clause 15)
- `Retiring specs and plans` / "Spec and plan files live" (shared; clause 16); `/ Reconcile the Deviations section` (shared; clauses 17 to 19); `/ Amend the spine` (no clause; 0.11.0 reworded it to point at the Spine bullet, and no shipped route carries that rewording)
- `Spine / Amend only at events` in a template-origin Spine section (shared; clause 20, in its nested plan-retirement bullet)

Decision 17 gives what the shipped "Prerequisites" paragraph gives: a member whose section is absent is left out and reported. Listing another repository's status stays a recipe in `references/cross-repo.md`, not a migration item, and migration still never adds `## Promotion path` to carry clause 14.

## Architecture

### New files

- `references/contract-upgrade.md`: the block grammar, the default rule, the table of defaults in decision 11, the map, the sets' members, decision 38's insertions for a hand-rolled Spine section, and the rule for template authors (when a row is needed, and that a block's wording must be valid for every configuration).
- `scripts/contract_upgrade.py`: the splitter, the normaliser, the differ, the map parser, and the `diff` and `apply` commands. A third, maintainer-only command, `record-wordings`, appends the current templates' block hashes to the known-wordings list. It is safe to re-run, and migration never runs it.
- `scripts/known-wordings.txt`: decision 10.
- `tests/test_contract_upgrade.py`: the six checks and the further tests under "Testing". The narrow change starts the file with its fixture test; the redesign adds the rest.
- `tests/fixtures/contracts/`: six contracts rendered from the templates at 0.1.0 (`56221d6`), 0.6.0 (`7a1ca00`), 0.7.0 (`f33f81f`), 0.8.0 (`73897a1`), 0.9.0 (`69ec8e5`) and 0.10.0 (`3f21863`), checked in because a CI checkout may be shallow. The redesign adds a seventh, hand-edited from one of them, with a set member in local wording (decisions 32 and 33).

### Changed files

- `references/migrate-retrofit.md`: Detection keeps the conformance test with its project-line and Team-line rewrites (line 10), the hand-rolled lane, and the items that are not contract text (status Action, landing order, status Action files, the Wayfinding flag). The contract-text routes in lines 13 to 35, line 39's sentence list and line 43 are replaced by a pointer to `references/contract-upgrade.md`; so are line 10's derivation-note edit and line 11's marker proposal for a conformant contract, which the default rule and the map's absence row now carry. What those lines say that is not a route stays with the agent: where a value line goes and what it carries (lines 13 and 17) becomes the note of its map row, and line 35 keeps its questions about release tracking and its status remaps. The "Overlapping edit sets" merge rule (line 72) is replaced by decision 16 for the conformant lane.
- `skills/migrate-linear-tracking/SKILL.md`: Inventory runs `diff`; the `edits` family (line 52) becomes the default rule plus a pointer; the Spine merge-gate paragraph (line 61) keeps its edit for a hand-rolled Spine section (decision 38) and otherwise points at the map; the Confirm literals (lines 90, 91 and 96) point at the map for contract-text literals and keep the literals for the status Action; the merge-gate line of Confirm (line 95) keeps separate approval for the validator and workflow files and takes decision 34 for the wording; Inventory carries the missing-interpreter literal ("Error handling"); Execute step 2 (line 109) runs `apply` and loses its clause-by-clause sentence; Report (line 133) keeps the three cross-repository lines with decision 33's triggers.
- `references/cross-repo.md`: "The edit set's clauses" names each clause's block and restates its two "left out" bullets by block (decisions 31 and 33). Its opening paragraph (line 179) points at `references/contract-upgrade.md` in place of the retrofit reference and says that the audit, not migration, finds the set by its opening words. The phrases themselves do not change.
- `skills/linear-tracking/SKILL.md`: decision 26, in the narrow change.
- `tests/README.md` and `docs/guide.md`: decision 27. The "Unit tests" paragraph of `tests/README.md` also names the new script's tests.
- `CHANGELOG.md`: an entry at each of the two releases. `CONTRIBUTING.md`: its path table gains `scripts/`.
- `AGENTS.md`: one line under "Verify the affected behavior": "After editing a template, run `python3 scripts/contract_upgrade.py record-wordings` and commit `scripts/known-wordings.txt`; the test suite fails when a current block is missing from the list."
- `tests/test_promotion_path_contract.py`, `tests/test_completion_scope_contract.py`, `tests/test_folder_project_contract.py`, `tests/test_cross_repo_contract.py`, `tests/test_target_repo_contract.py`: the replaced tests and the scenario count, under "Testing".
- `tests/cross-repo-scenarios.md`, `tests/folder-project-scenarios.md`, `tests/promotion-path-scenarios.md`, `tests/target-repo-scenarios.md`: each scenario whose `unit:` tag names a replaced test is retagged to the test that replaces it, so the tag checks keep passing; cross-repository scenarios 112 to 116 are restated by block.
- `docs/specs/2026-12-05-cross-repo-parents-and-home-sweep-design.md` and `docs/specs/2026-11-28-target-repo-and-folder-projects-design.md`: a Status annotation naming this spec and the clauses it supersedes, and no other change.
- Both plugin manifests and `.claude-plugin/marketplace.json`: the version, at each release.

Unchanged: all three templates' text, `templates/status_action.py`, `templates/validate-spine.py`, setup (a fresh render needs no comparison), `references/fundamentals.md`, `references/settings-validation.md` (its `Cross-repository text / contract` and `Folder projects / contract text` rows read the same phrases as before).

### Why this shape

The upgrade route is a pure function of two texts: what does this contract lack, compared with the template. Today that function has no module; its implementation is an agent reading two long files beside a prose list, and its interface is the list. After this change the interface a template author must know is small (the block grammar, the default rule, the map's columns), a lot of behaviour sits behind it (splitting, pairing, normalising, classifying, placing, grouping into sets), and the seam is the script's two commands, which the tests cross exactly as migration does. Knowledge of the route moves from five places to one.

## Behavior

**Inventory.** In the conformant lane, migration runs:

```bash
python3 <plugin>/scripts/contract_upgrade.py diff docs/agents/issue-tracker.md
```

The output is JSON, one object per difference:

```json
{
  "id": "wc-repo-links-3f9a",
  "section": "Working conventions (every session)",
  "block": "Repo links outlive branches",
  "kind": "absent",
  "wording": null,
  "rows": ["set: promotion path text"],
  "added": 58,
  "removed": 0,
  "installed": null,
  "template": "- **Repo links outlive branches:** ..."
}
```

`kind` is `absent`, `differs`, `replaced-run` or `dropped`. `wording` is `known` or `unknown` for the installed text. `rows` names the map rows that cover the block. `added` and `removed` count words. A value line or configured block appears only with kind `absent`, and with no template text to write. An id is derived from the block's place and from both texts, so an id from an earlier run stops resolving once either text changes. The script exits non-zero only when the contract cannot be parsed or the map cannot be read. `diff` writes nothing.

**Confirm.** The agent builds the manifest from the differences and the map, and writes its wording. One line per difference; a feature set is one line listing its blocks; all known-older updates sit under one confirmation with their ids listed so any can be excluded; each local customization shows both texts with keep as the default; a shared block's line names its other sets. Value lines are proposed by the agent with their values, as today.

**Execute, step 2.** The agent runs:

```bash
python3 <plugin>/scripts/contract_upgrade.py apply docs/agents/issue-tracker.md --ids <approved ids>
```

`apply` recomputes the differences, refuses if any approved id no longer resolves, and otherwise writes exactly the approved units. Unapproved blocks stay byte for byte. Applying no ids leaves the file byte-identical. The agent then writes the approved value lines and any approved hand merge.

**Report.** For each declined row that carries a literal, the agent reports the literal, subject to the row's phrase (decision 19). An approved set reports each member it left in local wording (decision 32), and the cross-repository set reports its lines as decision 33 gives them. Nothing else about a declined unit is reported.

**Template authors.** Add or reword a block: nothing to do beyond running `record-wordings`. Add a line that holds a repository value: add a value-line row. Add a section whose rules other blocks depend on: add a set row naming its members and vocabulary. Add a lifecycle guard for an older contract: add a guard row.

## Rollout

**Narrow change (0.11.1).** It closes the gaps that matter most without waiting for the redesign, and it changes no template.

1. The promotion path's sentence set (`references/migrate-retrofit.md:39`) gains five blocks that 0.9.0 reworded for the path (`69ec8e5`) and that the set's list does not name today. Four speak of the entry branch: to-spec step 3 "Commit the spec file alone", "Repo links outlive branches", Retiring step 1 "Reconcile the Deviations section", and the installed Spine section's "Amend only at events" bullet. The fifth is the Team settings paragraph, reworded for a multi-row path. Other routes reach some of these blocks, for other clauses. "Branches carry the identifier" needs no addition: its change is the blocker rule, which the list already names. `MigrationTest.test_path_proposal_comes_with_sentence_set_and_action` gains the five names. The Spine bullet is offered as the target repository text set already offers its Spine phrases (`references/migrate-retrofit.md:15`): as an insertion, so the rest of the section stays as it is.
2. The six contract fixtures are checked in, with a test that each parses through `parse_contract` and `entry_branch` to a one-row path. That test opens `tests/test_contract_upgrade.py`.
3. "(0.6.0 and earlier)" is removed from the lifecycle skill (decision 26). The retrofit reference's "a contract from 0.6.0 or earlier" goes with the redesign, when decision 17 replaces the paragraph that holds it.

**The redesign (the next minor release when it lands; 0.12.0 if nothing else lands first).** Everything else in this spec.

**Order with other work.** The interview planned the redesign before the implementation of the cross-repository parents spec. That implementation merged first, as 0.11.0, so the order is now the narrow change, then the redesign. Other candidates from the architecture review are not decided here; one that rewrites the same retrofit lines would land before the redesign, and one that adds an upgrade edit would add a map row after it.

## Relation to the cross-repository parents spec

`docs/specs/2026-12-05-cross-repo-parents-and-home-sweep-design.md` is approved, planned and implemented (0.11.0). Its decision 19 gave migration a named set, "cross-repository text": detected by its opening words, compared clause by clause against twenty fixed phrases in `references/cross-repo.md`, each clause proposed "against the installed wording as its own diff", installable in part, with three report lines. Its decision 20 gave the audit a row that reads the same phrases.

What the redesign keeps: the set's name; its three report lines, word for word; the fixed phrases and the audit row that reads them; the rule that a clause whose section is absent is left out and reported; the two exceptions (no `## Promotion path`, no Spine section); the rule that migration never adds `## Promotion path` for it; and partial installation, which under this design means some member blocks are absent or left in local wording.

What the redesign changes: the unit. The set is approved whole and written as whole blocks (decision 31); a member in local wording is kept unless its own line is approved (decision 32); nothing is composed into installed wording by migration unless a person approves a hand merge as its own diff (decision 12). "Not placed" then means "left in local wording", and is reported per missing phrase (decision 33).

That spec is a record of its own design and is not rewritten. It takes a Status annotation naming this spec when the redesign is implemented, as the target repository and folder projects spec does.

## Existing repositories

- **Nothing changes until migration runs.** An installed contract is still changed only by `migrate-linear-tracking`, with each edit approved. The lifecycle skill's guards keep protecting a repository that never migrates or that declines an edit.
- **The first manifest is longer.** Blocks that never had a route are proposed for the first time. On the three real contracts above the raw count is 35 to 39 lines, and 14 to 24 once the known-older updates sit under one confirmation; the sets shorten it further. Later migrations show only what changed since.
- **A contract with a declined set** shows the set again, with its literal in the report, exactly as today.
- **A contract that took a set clause by clause under 0.10.0 or 0.11.0.** Where the clauses went into a bullet in the template's wording, the result is the template's current block and compares equal. Where they went into older or custom wording, the result is an unknown wording: it is shown with both texts and kept by default, and the audit, which reads phrases, still finds it complete. No such contract was available to check; none of the three real contracts has taken these sets.
- **A contract rendered before the rename (`c589ab6`).** The rename reworded three template blocks to name the plugin as bubblemech-spine: the `WAYFINDING-SECTION` and `SPINE-SECTION` markers, and the Spine section's `Read it via orientation` bullet. No route carries those rewordings today, and the narrow change adds none. Under the redesign each is a block in a known wording, proposed under the default rule; in a hand-rolled Spine section the bullet is left as it is (decision 36).
- **A contract with local customizations** keeps them unless a person approves otherwise: unknown wordings default to keep, and local additions are never shown.
- **A hard-wrapped or reformatted contract** compares equal under decision 8. One with curly quotes reads as customised and defaults to keep, which is the safe side.
- **A contract the retrofit merge produced from a hand-rolled file** is conformant afterwards and takes this route; its preserved local sections are local additions.
- **Fresh setup** renders the current template and is unaffected.

## Error handling

- **The contract cannot be parsed, or is not conformant.** `diff` exits non-zero with the reason. The conformance test still decides the lane before the script runs; a hand-rolled contract never reaches it.
- **The installed text changed between `diff` and `apply`.** `apply` writes nothing and names the ids that no longer resolve; the agent re-runs `diff` and returns to Confirm for those lines.
- **An unknown id.** `apply` writes nothing.
- **The map cannot be parsed, or a row names a block the template lacks.** The script exits non-zero. The `Release record` row is looked for in the template's fenced multi-row example. Test check 1 catches this before release.
- **`python3` 3.10 or later is not available.** Migration reports `SYNC-TODO: contract text not compared (python3 3.10 or later not found)` and continues with the items that are not contract text. Migration never falls back to comparing by eye and calling the contract current.
- **A block reads as customised only because of quoting or escapes.** It is shown with both texts, default keep. A person may approve the update.

## Considered and rejected

- **An enumerated route table with a coverage test.** One row per template unit, 60 to 77 rows, and a test that every unit has a row. It turns today's omission into a test failure, but every template edit still needs a table edit, and the interface stays as large as the template.
- **A generation stamp with a stepwise changelog.** The plugin version cannot be the generation; per-edit declines make a stamp untrue unless a list of declines sits beside it, and that list is the comparison this design computes; the changelog would ship old wording forever; and it invites every reader to branch on the stamp.
- **The agent compares, following a prose rule.** No script, but known wordings need hashing, and comparing two long files by eye is the step that fails today.
- **Section-sized units for unlabelled prose.** 60% of the template's words sit in unlabelled prose; one local sentence would make a whole section read as customised, and the known-wordings list would separate little.
- **Approval by clause inside a block.** It needs wordings the template never had, which no list of known wordings can recognise afterwards.
- **Keeping clause approval for the cross-repository set alone, because it has shipped.** Two unit sizes in one route; nineteen of the template's blocks would then be written by an agent composing text while the rest are written by the script, and eleven of those blocks are shared with sets that write whole blocks.
- **Letting an approved set overwrite a member in local wording.** Simpler, and it makes "installed" mean one thing, but it replaces a person's wording under an approval whose line is about something else.
- **Storing older wording text** to tell a local edit of the current wording from a local edit of an older one. It ships every old wording forever for one line of manifest text; showing both texts serves the reader as well.
- **Remembering declines** in the contract or beside it. A marker is a second thing to keep true; proposing again is cheap and honest.
- **Putting the script under `templates/`.** That directory means "goes into consuming repositories".

## Review against fundamentals

Every section of `references/fundamentals.md`, in its order:

- Source-of-truth principle: untouched. No Linear write or read is added. Holds.
- Config-as-flag: the contract is still trusted without probing Linear. The script reads no value and checks none; value lines stay with the agent and the contract values table. Holds.
- Entity mapping: untouched. Holds.
- Core metadata: untouched. Holds.
- No-duplication comments: untouched. Holds.
- Access ladder: the script needs no Linear access, so migration's contract-text step works on every rung. A missing interpreter is reported, never silently skipped. Holds.
- GitHub integration rule: untouched. Holds.
- Completion scope: the completion scope set still arrives whole and inert, and a contract still never carries the section without its dependent blocks. Holds.
- Project spine: a template-origin Spine section is compared block by block; a hand-rolled one is never rewritten by block; ratifying a spine stays with `setup-spine`. The merge-gate wording keeps its literal. A hand-rolled one in a conformant contract keeps today's insertions (decision 38). Holds.
- Lifecycle skill and activation: one label removed; every guard and absence default unchanged. Holds.
- Escalation criteria: untouched. Holds.

Against the designs this one changes the mechanics of:

- Migration design (`docs/specs/2026-08-27-migrate-linear-tracking-design.md`): an upgrade is still a merge a person approves, never a replacement; Wayfinder is still preserved; the flagged merges are untouched.
- Lifecycle and PR review designs: each new rule still reaches an existing contract as its own approved edit, now by default instead of by a hand-written route.
- Completion scopes and promotion path designs: a feature section still never arrives without the blocks that depend on it, and absence keeps its declared meaning. Changed: the dependent text is whole blocks, not sentences.
- Target repository and folder projects design: its two sets keep their names, literals and all-or-nothing approval. Changed: "sentence-level replacement" and per-clause approval inside a shared bullet become whole-block updates (decisions 15 and 16). That spec takes a Status annotation at implementation.
- Cross-repository parents design: its set keeps its name, phrases, report lines, prerequisites and audit row. Changed: its decision 19's clause-by-clause proposal and placement become whole-block writes, with a member in local wording kept unless approved on its own line (decisions 31 to 33). The lifecycle rules it added, which the plugin's skills apply whatever the contract holds, are untouched.

## Testing

Six checks in `tests/test_contract_upgrade.py`, which imports the script's splitter so the tests and migration cross the same seam:

1. Every map row names a block or section that exists in the current templates. The `Release record` row is checked against the template's fenced multi-row example, the only place the template shows that line.
2. Each feature set that names a vocabulary lists every block outside its section that uses it, or carries a written exemption for it. Three sets name none (completion scope text, to-spec binding, target repository text) and are checked by 1 alone.
3. Every label `parse_contract` and `entry_branch` read is a value-line or configured row marked machine-read.
4. Round trip: on each of the six fixtures, approving every proposal yields the current template's blocks, and the value lines are untouched.
5. Each fixture, before and after the round trip, parses to a one-row path.
6. Applying no ids is byte-identical.

Also: the known-wordings subset test (every block of the current three templates hashes into the list, value lines apart, as decision 10 excludes them); the guard-phrase test (decision 20); the one-label test (decision 37); a pairing test for decision 7's two rules, with a configured block's item beside a short local item; unit tests of the normaliser against CRLF, hard wrapping, bullet characters, renumbering and curly quotes; `apply`'s refusal when the text changed; a check that the migration skill carries the missing-interpreter literal; and a check that `diff` proposes nothing inside a hand-rolled Spine or Wayfinding operations section (decisions 3 and 38).

Replaced in the redesign, not kept beside the new checks:

- `tests/test_promotion_path_contract.py`: `MigrationTest.test_path_proposal_comes_with_sentence_set_and_action` (line 794), `MigrationTest.test_status_flow_repair_sentence_is_its_own_item` (line 805) and `MigrationTest.test_declines_have_distinct_sync_todos` (line 868).
- `tests/test_completion_scope_contract.py`: the literal check at line 145, in `test_setup_and_migration_opt_in`.
- `tests/test_folder_project_contract.py`: `MigrationTest`'s `test_two_named_edit_sets`, `test_extras_edit_carries_the_line_alone`, `test_never_a_folder_file_without_its_edit_set` and `test_skill`.
- `tests/test_cross_repo_contract.py`: `MigrationTest`'s `test_named_set_and_detection`, `test_three_report_lines_in_both_files`, `test_prerequisites_older_wording_and_overlap`, `test_promotion_path_is_not_added_by_the_set` and `test_confirm_and_report`. The three report lines stay asserted, through the map row. `test_setup_asks_nothing_new` stays.
- `tests/test_target_repo_contract.py`: `PackagingTest`'s scenario count (line 225) rises from 40 to 41.

That list was checked by removing the replaced retrofit lines from a scratch copy of `2d09d94` and running the suite: eleven tests fail, the ten above that read the retrofit reference and no other. `test_skill` and `test_confirm_and_report` read the migration skill instead.

Added for decisions 32 and 33: a fixture with one set member in local wording, checked to survive an approved set and to produce the "not placed" line for each phrase it lacks.

Not mechanically testable: an agent following the migration skill. That is covered by the acceptance scenarios in `tests/README.md`, run by a person in a scratch repository, from both Claude Code and Codex. No scenario here needs a live Linear workspace for the contract-text step; the scenarios that provision or backfill still do.

## Open questions

None. Every question asked was answered: the interview's rounds, the rounds after 0.11.0 merged, and the one the read of 2026-12-10 raised (decision 38).

## Open before building

Three checks that can only be made at build time. Every other item that was open when this spec was written out was settled with your human partner on 2026-12-10: decisions 7, 17 and 34 to 38, the two extra promotion path members, the map's size, the report line for a missing interpreter, and the maintainer command.

1. **Codex.** Run `diff` and `apply` from a Codex session before release.
2. **A contract that took the cross-repository set under 0.11.0.** Check one, once one exists, against "Existing repositories".
3. **The version numbers in "Rollout"**, against whatever has merged by then. The rename is listed as unreleased in `CHANGELOG.md`.

## Out of scope

- The hand-rolled merge lane, its skeleton and its flagged merges.
- Everything migration does that is not contract text: the status Action and its files, landing order, provisioning, backfill, folder files, the `AGENTS.md` blocks, the `linear-graphql.md` copy.
- Updating any installed contract outside a migration run.
- Merging a local edit with a template change automatically.
- Any change to template wording, to setup, or to what the lifecycle skill does at run time.
- The other candidates from the architecture review.
