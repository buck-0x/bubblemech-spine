# Contract Upgrade: Blocks, the Default Rule, and the Map

Read during `/migrate-linear-tracking` for a conformant tracker contract, and before editing a template. Migration compares the installed contract with the current templates block by block, with `python3 <plugin>/scripts/contract_upgrade.py diff docs/agents/issue-tracker.md`, and writes approved units with `python3 <plugin>/scripts/contract_upgrade.py apply docs/agents/issue-tracker.md --ids <approved ids>`. This file holds everything that comparison cannot know by itself. The script and the tests parse the map and the member lists below; they are the only copy.

## Blocks

- **Block:** one list item together with its nested items, one paragraph, one table, one fenced code block, or one marker comment. Headings delimit sections and are not blocks.
- **Unit:** the thing migration proposes, approves and writes. A unit is one block, or one whole section when the section is absent from the installed contract.
- **Replaced run:** adjacent installed blocks in one section that pair with no template block, standing where adjacent template blocks pair with no installed block. The two runs are one proposal, never a deletion plus an insertion.
- **Label:** a list item's bold lead (`**Status flow**`) or, on a value line, the text before the colon (`Team`). Only a list item has a label; a paragraph that opens in bold has none. A label names one block in a section. Where an installed section holds several blocks with one label, the first pairs by label and every later one is a local addition, never proposed for anything.
- **Section:** a `##` or `###` heading and the blocks under it, up to the next heading. A block belongs to the section of its nearest heading. A `###` section lies inside its `##` section and is written `<## section> > <### section>`; an absent `##` section is one unit together with its `###` sections. Text before the first `##` is the section `(intro)`.
- **Template-origin:** said of an installed Spine or Wayfinding operations section that started from this plugin's section template. A section that did not is **hand-rolled**. The test: the section's opening block is a known wording (a wording some revision of the template had), or it begins with the current section template's first sentence. A hand-rolled section is never rewritten.

A block is named `<section> / <label>`, or `<section> / "<opening words>"` when it has no label; a section is named `## <name>`. For example: `Working conventions (every session) / Status flow`, `Retiring specs and plans / "Spec and plan files live"`, `Completion scope and release stages > Entry evidence / "| Stage | Entry evidence |"`, `## PR review`. A label matches exactly. Opening words match the start of the block's text after normalising (line endings, runs of whitespace, list markers and table padding), with the list marker dropped and `**` marks dropped on both sides. The Spine and Wayfinding operations sections are named as their section templates write them, standing where their markers sit in the contract template. The Coordination section has a marker and no block names: nothing inside it is compared.

## The default rule

A template unit nobody listed is proposed by default. Migration compares the installed contract with the current template and proposes every unit that is absent or that differs, each as its own manifest line with an exact diff. A template author who adds or rewords a block has to do nothing for it to reach existing contracts.

The default answer follows from the wording:

| Installed block | Template | Proposal | Default |
|---|---|---|---|
| Absent | Has it | Add, at the template's position | Add |
| Known older wording | Differs | Update to the current wording. All such lines sit under one confirmation, and each can be excluded by id. | Update |
| Unknown wording, pairs with a template block | Differs | One line showing both texts, labelled a local customization | Keep |
| Known wording, no template partner | Dropped it | Remove, as its own line | Remove |
| Unknown wording, no template partner | Never had it | None. A local addition is never proposed for anything. | (not shown) |

A declined update is not remembered. It is proposed again at the next migration. Nothing is written into the contract to mark a decline.

Block order is never compared. A contract whose blocks were reordered inside a section is not proposed for anything on that account.

A block both locally edited and changed by the template is one proposal showing both texts, default keep. The script cannot tell this case from a local edit of the current wording, because it stores no text, so every unknown wording that pairs with a template block is shown this way. You may offer a hand merge of the two texts as a separately approved exact diff. An approved hand merge is itself an unknown wording at the next migration and is shown again.

Approving a set never overwrites a local customization. A member block in unknown wording is listed apart on the set's manifest line, with both texts, and is written only when its own id is approved or a hand merge is approved. This holds for all six sets. A person's wording survives unless that person approves its replacement.

## The map

The map holds only what comparing two texts cannot know. Each row is one line. Kinds:

- **feature set:** a named group of whole blocks, and usually one section, approved together under one manifest line. Block holds the set's name and Section its own section, where it has one. Condition says when the set is proposed: a set is a manifest line only while its Condition holds. A set that is not proposed leaves no decline literal, and each block it lists is then an ordinary unit under the default rule, unless another proposed set lists it. An approved set writes every block it lists, but only where the block's section is installed or approved in the same run; a listed block whose section is absent arrives with that section. A block that two sets share updates as a whole when any approved line covers it, and its manifest line names the other sets the block belongs to.
- **decline literal:** a unit or section that leaves its `SYNC-TODO:` literal in the report when its update is declined. With a phrase, the literal is reported only when the declined block lacks that phrase. Any other declined unit keeps its text and leaves nothing in the report; a declined set still reports its literal while a block of its own is missing or differs.
- **value line:** a block written from repository values. It is reported only as present or absent and never compared; you write it from the migration skill's contract values table, or as its row's Note says. Its Note begins `machine-read` when `parse_contract` or `entry_branch` reads its label.
- **configured block:** a block that setup or migration writes from repository choices without a placeholder. It is reported only as present or absent and never proposed for rewrite; its items take no part in pairing.
- **absence is valid:** a unit whose absence is a complete configuration.
- **never rewrite:** a section the script writes nothing in.
- **flagged:** text reported for a person, never approved as a write.
- **runtime guard:** an index of the lifecycle skill sentences that protect a session working from a contract that lacks, or kept an older wording of, a unit. A test checks that each quoted phrase exists in the skill. The guards themselves stay word for word.

| Kind | Section | Block | Condition | Decline literal | Phrase | Vocabulary | Note |
|---|---|---|---|---|---|---|---|
| feature set | Promotion path | promotion path text | The team's branch rules show a branch-specific merge rule into a non-completed state, or your human partner asks. One manifest line together with the multi-row `## Promotion path` section and the status Action: declining either declines the line and writes no path section. | `SYNC-TODO: promotion path not configured` | | `entry branch`, `entry step` | Detect the path as setup step 5c does. Brings the Spine merge-gate wording with `Spine / Amend only at events`. |
| feature set | Completion scope and release stages | completion scope text | `## Completion scope and release stages` is absent. The section arrives reading `Release tracking: off` with the unmapped table. | `SYNC-TODO: completion scope section not installed` | | | Turning release tracking on, the stage mapping, the label, the owner and the per-issue opt-ins stay separate questions, as setup step 5a asks them. |
| feature set | Publishing specs (to-spec) | to-spec binding | `## Publishing specs (to-spec)` is absent. Its companions are offered only when the section is accepted or already present. | `SYNC-TODO: to-spec binding not installed` | | | Declining the section offers none of its companions. |
| feature set | | target repository text | Any member is absent or differs. | `SYNC-TODO: target repository text not installed` | | | Brings the Spine merge-gate wording with `Spine / Amend only at events`. |
| feature set | | folder project text | Any member is absent or differs. | `SYNC-TODO: folder project text not installed` | | `**Which project a new item goes to.**` | Migration writes no folder file unless this set is approved in the same run or already installed; installed means no member is absent in `diff`. |
| feature set | | cross-repository text | Any member is absent or differs. | `SYNC-TODO: cross-repository text not installed` | | `references/cross-repo.md`, "The edit set's clauses" | Its two `incomplete` report lines and their triggers stay in `references/cross-repo.md`. Never adds `## Promotion path` to carry clause 14. Brings the Spine merge-gate wording with `Spine / Amend only at events`. |
| decline literal | PR review | | The section is absent, or present without the template's lifecycle guidance. | `SYNC-TODO: PR review contract guidance not upgraded` | | | Repository-specific requirements and exemptions are kept verbatim. |
| decline literal | Working conventions (every session) | Status flow | The bullet differs from the template. | `SYNC-TODO: status flow repair sentence not installed` | `Status repaired to` | | Until approved, the lifecycle's repair rule qualifies an older contract's wording. |
| decline literal | Spine | Amend only at events | In a template-origin Spine section, the bullet differs from the template. | `SYNC-TODO: spine merge-gate guidance not upgraded` | `only on GitHub Enterprise` | | Can be declined on its own only when no set that lists the block is approved. In a hand-rolled Spine section the phrase is offered as an insertion (see "A hand-rolled Spine section"). |
| value line | Where issues live | Team | | | | | machine-read. Written as `Team: <key> (id <id>)`; a Team line naming a team outside its project's teams is proposed as a one-line rewrite carrying the derived key and id. |
| value line | Where issues live | Project | | | | | machine-read. A missing project line, or one reading `none`, is proposed as a one-line rewrite (an addition directly under the Team line when absent) carrying the provisioned project's real name and id. |
| value line | Where issues live | Shared with other repositories | | | | | machine-read. Goes directly under the Project line, carrying the value from the migration skill's contract values; it arrives with folder project text. |
| value line | Where issues live | Also works issues from | | | | | Proposed alone as its own one-line edit directly under the Project line (under the Shared line when that is installed or approved), carrying the list from the migration skill's contract values (`none` unless your human partner names projects). |
| value line | Where issues live | GitHub integration installed | | | | | machine-read. |
| value line | Where issues live | Repository property | | | | | Proposed as its own one-line edit directly under the GitHub integration line, carrying the property names from the migration skill's contract values. |
| value line | Where issues live | API key variable | | | | | Proposed as its own one-line edit directly under the Repository property line (the last value line installed, when that one is absent), carrying the name from the migration skill's contract values. A contract without the line reads as `LINEAR_API_KEY`. |
| value line | Promotion path | Status driver | | | | | machine-read. |
| value line | Promotion path | Also merged on this team | | | | | machine-read. |
| value line | Promotion path | Role statuses | | | | | machine-read. |
| value line | Promotion path | Secret store | | | | | machine-read. A contract without the line reads as `repository`. |
| value line | Promotion path | Release record | | | | | machine-read. Written only on a multi-row path; the template shows it only inside its fenced multi-row example. |
| value line | Completion scope and release stages | Release tracking | | | | | machine-read. |
| value line | Completion scope and release stages > Stage mapping | Scope label | | | | | machine-read. |
| value line | Completion scope and release stages > Stage mapping | Release owner | | | | | |
| value line | Completion scope and release stages > Stage mapping | Production authorization | | | | | |
| value line | Spine | Claim staleness window | | | | | Not in the contract values table: when a template-origin Spine section lacks it, you write the bullet from `templates/spine-section.linear.md` as it stands, with its `72 hours`. A repository's own number is kept. |
| configured block | Triage labels | "(no overrides)" | | | | | The override list; reported only when absent. |
| configured block | Promotion path | "\| Step \| Reached when \| This team's status \|" | | | | | machine-read. The Promotion path table. |
| configured block | Completion scope and release stages > Stage mapping | "\| Stage \| Meaning \| This team's status \|" | | | | | machine-read. The Stage mapping table. |
| absence is valid | Promotion path | | | | | | A contract without it has a one-row path. Proposed only through its set, or when a renamed role status, a completed state other than Done, or a secret store other than `repository` needs a line. |
| absence is valid | Retiring specs and plans | WAYFINDING-SECTION | | | | | Absent when the Wayfinding operations section is installed; never reported absent. |
| absence is valid | Retiring specs and plans | SPINE-SECTION | | | | | Absent when the Spine section is installed; still proposed when the contract has neither the section nor the marker. |
| absence is valid | Retiring specs and plans | COORDINATION-SECTION | | | | | Absent when the Coordination section is installed; still proposed when the contract has neither the section nor the marker. |
| never rewrite | Coordination | | Always. | | | | Every line is a repository value or a grant your human partner gave. Migration's own coordination item writes the section (`references/migrate-retrofit.md`); the script compares and writes nothing in it. |
| never rewrite | Wayfinding operations | | The installed section is hand-rolled. | | | | Preserved verbatim. |
| never rewrite | Spine | | The installed section is hand-rolled. | | | | The insertions under "A hand-rolled Spine section" apart. |
| flagged | Wayfinding operations | | A hand-rolled section reads closure from the state type alone. | | | | Reported for a person, never approved as a write. |
| runtime guard | skills/linear-tracking/SKILL.md | | | | `a folder file under a contract without the routing paragraph` | | |
| runtime guard | skills/linear-tracking/SKILL.md | | | | `These ownership and terminal-state guards also qualify older contracts` | | |
| runtime guard | skills/linear-tracking/SKILL.md | | | | `even when an older contract lacks a PR review section` | | |
| runtime guard | skills/linear-tracking/SKILL.md | | | | `This repair rule qualifies an older contract's "never set them manually"` | | |
| runtime guard | skills/linear-tracking/SKILL.md | | | | `an older definition lacks that test` | | |
| runtime guard | skills/linear-tracking/SKILL.md | | | | `an older definition's "in the configured project" does not drop a parent` | | |
| runtime guard | skills/linear-tracking/SKILL.md | | | | `an older contract's "caught by title dedup" means` | | |
| runtime guard | skills/linear-tracking/SKILL.md | | | | `a contract without it defines no to-spec parents` | | |
| runtime guard | skills/linear-tracking/SKILL.md | | | | `` (`references/folder-projects.md` for an older contract) `` | | |

A block that no row names, the derivation note and the lifecycle text included, is an ordinary unit under the default rule.

## Feature sets

A set that lists a section does not thereby name the blocks inside it: the section is one unit while it is absent, and once it is installed its blocks are ordinary units, or members of whichever sets name them. A block listed under one set inside another set's section is written only when that section is installed or approved in the same run. A set's vocabulary is the words that mark a block as belonging to it: every template block outside the set's own section that uses them is a member or an exemption.

### promotion path text

Proposed with the multi-row `## Promotion path` section and the status Action, as one manifest line.

Members:

- `Working conventions (every session) / Status flow` (shared)
- `Working conventions (every session) / Completion` (shared)
- `Working conventions (every session) / Branches carry the identifier` (shared; it holds the blocker rule)
- `Completion scope and release stages > Entry evidence / "| Stage | Entry evidence |"` (Ready for Dev's evidence)
- `Publishing specs (to-spec) / Closing the parent` (shared)
- `Retiring specs and plans / "Spec and plan files live"` (shared; the retirement trigger)
- `Publishing specs (to-spec) / Commit the spec file alone`
- `Working conventions (every session) / Repo links outlive branches`
- `Completion scope and release stages > Team settings while release tracking is on / "Required, reported by setup"` (it names no entry branch, but was reworded for a multi-row path)
- `Retiring specs and plans / Reconcile the Deviations section` (shared)
- `Spine / Amend only at events` (shared; in a template-origin Spine section)
- `Publishing specs (to-spec) / "A to-spec parent is"` (shared)
- `Completion scope and release stages > Entry evidence / "A release-scope issue's description carries"`
- `Completion scope and release stages > Entry evidence / "A deployment record that is also"`
- `Completion scope and release stages > Closure route / "An implementation PR that merges"` (shared)
- `Completion scope and release stages > Feature pattern / "A feature parent carries the release scope"`

Exempt:

- `Where issues live / Stale-copy check` (names the entry branch with its own fallback; arrives only with folder project text)
- `Publishing specs (to-spec) / Finding and reading a spec parent` (names the lead repository's entry branch, not this contract's path; a member of cross-repository text)
- `Recording deviations / "Under a cross-repository parent, a deviation found"` (names the lead repository's entry branch; a member of cross-repository text)

### completion scope text

Proposed when `## Completion scope and release stages` is absent. The questions about release tracking stay with you, asked separately.

Members:

- `## Completion scope and release stages`
- `Working conventions (every session) / Status flow` (shared)
- `Working conventions (every session) / Completion` (shared)
- `Working conventions (every session) / Branches carry the identifier` (shared)
- `Publishing tickets (to-tickets) / Completion scope at publishing`
- `Retiring specs and plans / "Spec and plan files live"` (shared; the scope paragraph)
- `Retiring specs and plans / "Create a Linear Document"` (shared; the preface forms)

### to-spec binding

The section is proposed when absent; its companions are offered only when the section is accepted or already present. `Publishing tickets (to-tickets) / "If the source is an existing Linear issue"` and `Working conventions (every session) / Status flow` carry to-spec clauses, but they are ordinary shared blocks and update whole.

Members:

- `## Publishing specs (to-spec)`
- `Publishing specs (to-spec) / "A to-spec parent is"` (shared)
- `Publishing tickets (to-tickets) / Spine walk before publishing` (shared)
- `Recording deviations / "While a spec's work is in flight"`
- `Recording deviations / "When you knowingly depart"`
- `Retiring specs and plans / "Spec and plan files live"` (shared)
- `Retiring specs and plans / Reconcile the Deviations section` (shared)
- `Retiring specs and plans / "Delete the spec file and the plan file"` (step 5)
- `Retiring specs and plans / "Commit the deletions and the ledger row together"` (step 6)

### target repository text

Proposed whenever a member is absent or differs, conformant contracts included.

Members:

- `(intro) / "Issues for this repo live in Linear"`
- `How to talk to Linear / "Neither, or Linear unreachable mid-task"` (item 3)
- `Spine / Read it via orientation` (in a template-origin Spine section)
- `Spine / Amend only at events` (shared; in a template-origin Spine section)

### folder project text

Proposed whenever a member is absent or differs. Migration reads the set's state from `diff`: installed means no member is absent.

Members:

- `Where issues live / Shared with other repositories` (a value line; you write the value)
- `Where issues live / "The project is this repo's home"`
- `Where issues live / "**Which project a new item goes to.**"`
- `Where issues live / An existing issue keeps its project`
- `Where issues live / Children follow their parent` (shared)
- `Where issues live / New top-level work`
- `Where issues live / Stale-copy check`
- `` Where issues live / "The plugin reference `references/folder-projects.md`" ``
- `Publishing specs (to-spec) / Create the parent issue`
- `Publishing specs (to-spec) / "A to-spec parent is"` (shared)
- `Publishing specs (to-spec) / Finding and reading a spec parent` (shared)
- `Publishing tickets (to-tickets) / "If the source is an existing Linear issue"` (shared)
- `Working conventions (every session) / Completion` (shared)
- `Retiring specs and plans / "Create a Linear Document"` (shared)
- `Retiring specs and plans / "Order matters"`
- `Wayfinding operations > The map / "The map is one Linear issue"` (in a template-origin Wayfinding operations section)
- `Wayfinding operations > The map / Find a live map by label` (in a template-origin Wayfinding operations section)
- `Wayfinding operations > Tickets / "Each ticket is a sub-issue of the map"` (in a template-origin Wayfinding operations section)

### cross-repository text

Proposed whenever a member is absent or differs. Nineteen blocks: the three bullets the set adds, fifteen that carry the twenty clauses of `references/cross-repo.md`, "The edit set's clauses", and one that only points at clause 20. A member whose section is absent is left out and reported as that file says; the paragraph under `Also merged on this team` is left out silently in a contract without `## Promotion path`, and so is the Spine bullet in a contract without a Spine section.

Members:

- `Publishing tickets (to-tickets) / Tickets that land in another repository`
- `Publishing tickets (to-tickets) / Order across repositories`
- `Publishing tickets (to-tickets) / PR words and the status Action's reach`
- `Where issues live / Children follow their parent` (shared; clause 1)
- `Publishing tickets (to-tickets) / "If the source is an existing Linear issue"` (shared; clauses 2 and 3)
- `Publishing tickets (to-tickets) / Spine walk before publishing` (shared; clause 4)
- `Publishing specs (to-spec) / Finding and reading a spec parent` (shared; clauses 5 and 6)
- `Publishing specs (to-spec) / Closing the parent` (shared; clause 11)
- `Working conventions (every session) / Status flow` (shared; clause 7)
- `Working conventions (every session) / Completion` (shared; clauses 8 and 12)
- `Working conventions (every session) / Branches carry the identifier` (shared; clause 10)
- `Completion scope and release stages > Closure route / "Release-scope issues never complete through PR events"` (clause 9)
- `Completion scope and release stages > Closure route / "An implementation PR that merges"` (shared; clause 13)
- `Promotion path / "**Also merged on this team** names"` (clause 14; only where the section is installed)
- `Recording deviations / "Under a cross-repository parent, a deviation found"` (clause 15)
- `Retiring specs and plans / "Spec and plan files live"` (shared; clause 16)
- `Retiring specs and plans / Reconcile the Deviations section` (shared; clauses 17 to 19)
- `Retiring specs and plans / Amend the spine` (no clause; it points at the Spine bullet)
- `Spine / Amend only at events` (shared; clause 20, in its nested plan-retirement bullet; in a template-origin Spine section)

## A hand-rolled Spine section

Wherever a contract's Spine section fails the template-origin test, in either lane (a conformant contract's `edits` or a hand-rolled adapter's `merge`), the script writes nothing in that section, and migration offers only the three insertions below, each on its own line, shown as an exact diff and approved on its own, as for a set member in local wording; it writes nothing else there:

- the merge-gate wording, which holds the phrase `only on GitHub Enterprise`;
- the two `for this repository` phrases of target repository text, one after `orient-spine` and one after `amend-spine`;
- clause 20 of cross-repository text, `leaves a member ticket's file list and its SPINE-TODO lines alone`, in the plan-retirement bullet.

The rest of the section stays as it is. The merge-gate literal and the sets' report lines follow the phrase: each is reported while the section lacks it, so the audit's rows still agree. A template-origin Spine section is unaffected and takes whole blocks.

## For template authors

Add or reword a block: nothing to do beyond running `record-wordings`. Add a line that holds a repository value: add a value-line row. Add a section whose rules other blocks depend on: add a set row naming its members and vocabulary. Add a lifecycle guard for an older contract: add a guard row.

After editing a template, run `python3 scripts/contract_upgrade.py record-wordings` and commit `scripts/known-wordings.txt`; the list holds the hash of every wording any template revision had for a block, and migration never runs the command.

Write every block's wording to be valid for every configuration: with a section absent, with release tracking off, with a one-row path. A set writes the template's current wording of each block it lists whatever the contract's configuration, and composes no wording the template never had; a composed wording would be an unknown wording at the next migration and would stop updating.
