# The Contract Upgrade Map. Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Replace migration's hand-kept list of contract-text edits with one default rule over template blocks, one map of exceptions, and a plugin-side script that compares an installed contract with the current templates and writes the approved units; first close the five gaps in the promotion path set without waiting for that.

**Architecture:**

- Two releases, two pull requests, one issue (`buck-0x/bubblemech-spine` issue 25). Part 1 (Tasks 1 to 4) is the narrow change, plugin 0.11.1: prose, fixtures and one label, no template edit and no script. Part 2 (Tasks 5 to 13) is the redesign, the next minor release.
- One new module, `scripts/contract_upgrade.py`: a splitter, a normaliser, a map parser, a differ, and three commands (`diff`, `apply`, and the maintainer-only `record-wordings`). Its interface is those commands and the JSON they print; migration and the tests cross that same seam. It reads the three templates, the map and the known-wordings list from the plugin, and takes no Linear, network or inventory input.
- One new reference, `references/contract-upgrade.md`, holds the block grammar, the default rule, the map and each feature set's members. It is the only copy: the agent reads it, the script and the tests parse it. The cross-repository set's fixed phrases stay in `references/cross-repo.md`, where the audit reads them, and the map points there.
- `references/migrate-retrofit.md` shrinks to the hand-rolled lane and the items that are not contract text. `skills/migrate-linear-tracking/SKILL.md` runs `diff` at Inventory and `apply` at Execute step 2; it still words the manifest, writes value lines, and does everything that is not contract text.
- The tests that pin today's prose list are replaced in the task that removes the prose, never kept beside the new checks (decision 30).

**Tech Stack:** Markdown skills, templates, and references; one Python 3.10 standard-library script under `scripts/`; Python 3 `unittest` tests (`python3 -m unittest discover -s tests`); `git` and `gh` in scratch repositories for the behavior scenarios.

**Spec:** `docs/specs/2026-12-08-contract-upgrade-map-design.md`, approved for planning on 2026-12-10 and on `main` once pull request 26 merges. "Decision N" below is that spec's numbering. Read its "Terms", "The map", "Feature sets", "Behavior" and "Error handling" before any task in Part 2; this plan cites them and does not restate them.

**Out of this plan:** everything under the spec's "Out of scope"; any change to template wording, to setup, or to what the lifecycle skill does at run time; the other candidates from the architecture review; any run against a private contract (the spec's counts on three real contracts are not re-run here, and nothing from a private repository goes into this one).

## Global Constraints

- **Checked against** `origin/main` at `c589ab6` (plugin 0.11.0, 805 tests passing). Line numbers below are from that commit; re-read each cited line before editing it. Part 2 was checked again on 2026-12-11 against `f58637c` (plugin 0.11.1, 809 tests passing), where Part 1 landed with ten blocks added to line 39's list, not five.
- **Python 3.10 or later, standard library only** (decision 21). CI runs the suite on 3.10 and 3.13.
- **No file under `templates/` changes** in either part. `references/fundamentals.md`, `references/settings-validation.md` and the setup skill do not change either.
- **Exact strings from the spec.** Copy these character for character:
  - `SYNC-TODO: promotion path not configured`
  - `SYNC-TODO: completion scope section not installed`
  - `SYNC-TODO: to-spec binding not installed`
  - `SYNC-TODO: target repository text not installed`
  - `SYNC-TODO: folder project text not installed`
  - `SYNC-TODO: cross-repository text not installed`
  - `SYNC-TODO: cross-repository text incomplete (<section> not installed)`
  - `SYNC-TODO: cross-repository text incomplete (<clause> not placed)`
  - `SYNC-TODO: PR review contract guidance not upgraded`
  - `SYNC-TODO: status flow repair sentence not installed`, with the phrase `Status repaired to`
  - `SYNC-TODO: spine merge-gate guidance not upgraded`, with the phrase `only on GitHub Enterprise`
  - `SYNC-TODO: contract text not compared (python3 3.10 or later not found)` (new)
  - Kinds in the JSON: `absent`, `differs`, `replaced-run`, `dropped`. Wordings: `known`, `unknown`.
  - The pairing threshold is `0.4`.
  - The commands: `python3 <plugin>/scripts/contract_upgrade.py diff docs/agents/issue-tracker.md` and `python3 <plugin>/scripts/contract_upgrade.py apply docs/agents/issue-tracker.md --ids <approved ids>`.
  - The line for `AGENTS.md`: "After editing a template, run `python3 scripts/contract_upgrade.py record-wordings` and commit `scripts/known-wordings.txt`; the test suite fails when a current block is missing from the list."
- **Set names**, lower case as the spec writes them: `promotion path text`, `completion scope text`, `to-spec binding`, `target repository text`, `folder project text`, `cross-repository text`.
- **Writing rules.** No em dashes or en dashes in any new or changed file (tests check). Address the reader's principal as "your human partner". For the design, say module, interface, implementation, seam; never "component", "service", "API" or "boundary".
- **History is kept.** Specs and plans are never rewritten. The two earlier specs named in Task 12 take a Status annotation and nothing else.
- **Both agents.** Every procedure the skill gains must run from Claude Code and from Codex. The script is reached as `<plugin>/scripts/contract_upgrade.py`, the way the skill already reaches `<plugin>/templates/status_action.py`.
- **This repository's process.** Read issue 25 first (`gh issue view 25`). Work in a worktree under `.claude/worktrees/`, on a branch cut from fresh `origin/main` whose name carries `25`. Before each pull request run `python3 -m unittest discover -s tests` and `git diff --check origin/main...HEAD`, and parse the changed manifests. Use `.github/pull_request_template.md`. Do not run this plugin's skills against this repository; acceptance scenarios run in scratch repositories. Do not create or update Linear issues for this work.
- **Commit only what each step names.** Stage paths exactly.

## Review Focus

Five inputs the spec implies and states no test for. Each is pinned by a test in the task named.

1. **A fence that holds a heading or a list item.** The contract template has two: lines 114 to 123 (the multi-row example, with `- Release record:`) and lines 177 to 185 (`## Release evidence`). A splitter that opens a section or a block inside a fence misplaces every later block. Task 5, `test_a_fence_opens_no_section_and_no_block`.
2. **A hard-wrapped or CRLF contract.** Every block must compare equal (decision 8), and a decline phrase split across two lines must still be found. Task 5, `test_layout_compares_equal`; Task 8, `test_lacks_reads_through_hard_wrapping`.
3. **A section written whole that carries a placeholder.** `## Completion scope and release stages` holds `{{RELEASE_TRACKING}}`. A contract must never keep one. Task 9, `test_a_written_section_reports_its_placeholders`; Task 11, `test_written_sections_keep_no_placeholder`.
4. **A local addition beside a block the template changed.** A short local bullet must not pair with an unrelated template block, and must never be proposed for removal. Task 8, `test_a_local_wording_is_shown_and_a_local_addition_is_not` and `test_configured_items_are_left_out_of_pairing`.
5. **`apply` run twice, or after an edit.** The second run must refuse and leave the file byte for byte. Task 9, `test_a_second_run_refuses` and `test_a_changed_text_refuses`.

## Questions for your human partner

None blocks a task; each has the default this plan takes.

1. **The rename's three rewordings** (`c589ab6`: the two markers and the Spine section's `Read it via orientation` bullet) are not in the narrow change, as the spec says. They reach existing contracts with the redesign. Default: leave it so.
2. **What 0.11.1 releases.** `CHANGELOG.md` lists the rename under "Unreleased", and the changelog's own rule is that a version lists everything that reached `main` since the last one. Default: Task 4 turns "Unreleased" into `0.11.1` with the narrow change added. Say so if the rename should ship under another number first (the spec's "Open before building", item 3).
3. **Three small additions to the script's interface that the spec does not name.** A `lacks` field on each difference (the phrases of its map rows that the installed text does not hold), so decisions 19, 33 and 35 are reported from a check and not by eye. A JSON result from `apply` that lists the placeholders left in what it wrote and the ids it left to the agent. A `--history` flag on `record-wordings`, which builds the list from every revision of the three templates and is how the first list is made. Default: all three.
4. **Nine guard rows, where the spec says "about 8".** Task 6 lists them; line 44 of the lifecycle skill holds four guard phrases, not three. Default: nine.
5. **The redesign's version.** Default 0.12.0, checked against `main` in Task 13.

## File Structure

| File | Part | Responsibility |
|---|---|---|
| `references/migrate-retrofit.md` | 1, 2 | Part 1: line 39's list gains five blocks. Part 2: keeps the hand-rolled lane and the items that are not contract text |
| `tests/fixtures/contracts/*.md` | 1, 2 | Six rendered contracts (Part 1), a seventh hand-edited one (Part 2) |
| `tests/test_contract_upgrade.py` | 1, 2 | Opened by Part 1's fixture test; holds every new check |
| `skills/linear-tracking/SKILL.md` | 1 | Line 44 loses one label |
| `scripts/contract_upgrade.py` | 2 | The module: splitter, normaliser, map parser, differ, `diff`, `apply`, `record-wordings` |
| `scripts/known-wordings.txt` | 2 | Flat, append-only SHA-256 list |
| `references/contract-upgrade.md` | 2 | Block grammar, default rule, the map, the sets' members |
| `skills/migrate-linear-tracking/SKILL.md` | 2 | Runs `diff` and `apply`; points at the map |
| `references/cross-repo.md` | 2 | The clause table names each clause's block |
| `tests/README.md`, `docs/guide.md`, `CONTRIBUTING.md`, `AGENTS.md`, `CHANGELOG.md` | 1, 2 | Scenario list, file table, path table, the maintainer line, release notes |
| Five `tests/test_*_contract.py` files, four `tests/*-scenarios.md` files | 2 | Replaced tests and their retagged scenarios |
| Two earlier specs under `docs/specs/` | 2 | Status annotation only |
| Three manifests | 1, 2 | Version at each release |

---

## Part 1: the narrow change (plugin 0.11.1)

Branch `brad/25-promotion-path-set-gaps`, cut from fresh `origin/main`. Its pull request says `Part of #25`, not `Fixes`.

### Task 1: The promotion path set names five more blocks

**Files:**
- Modify: `references/migrate-retrofit.md:39`
- Test: `tests/test_promotion_path_contract.py:794` (`MigrationTest.test_path_proposal_comes_with_sentence_set_and_action`)

**Interfaces:**
- Consumes: nothing.
- Produces: the sentence list Task 11 later replaces with a pointer.

- [ ] **Step 1: Extend the failing test.** Replace the `for sentence in (...)` tuple and add one assertion after the loop:

```python
        for sentence in ("Status flow", "Completion", "blocker rule", "Ready for Dev",
                         "Closing the parent", "retirement trigger",
                         "Commit the spec file alone", "Repo links outlive branches",
                         "Reconcile the Deviations section",
                         "Team settings while release tracking is on", "Amend only at events"):
            self.assertIn(sentence, body)
        self.assertIn("offered as an insertion so the rest of the section stays as it is", body)
```

- [ ] **Step 2: Run it and see it fail.**

Run: `python3 -m unittest tests.test_promotion_path_contract.MigrationTest.test_path_proposal_comes_with_sentence_set_and_action`
Expected: FAIL, `'Commit the spec file alone' not found`.

- [ ] **Step 3: Edit line 39.** Replace the list's end, `the to-spec "Closing the parent" bullet, and the retirement trigger.`, with:

```text
the to-spec "Closing the parent" bullet, the retirement trigger, the to-spec "Commit the spec file alone" step, "Repo links outlive branches", Retiring's "Reconcile the Deviations section" step, and the "Required, reported by setup" paragraph under "Team settings while release tracking is on". In an installed `## Spine` section the entry-branch wording of the "Amend only at events" bullet belongs to the item too, offered as an insertion so the rest of the section stays as it is.
```

Change nothing else on the line. The whole item stays one line, because the test reads the item as one line.

- [ ] **Step 4: Run the file.** `python3 -m unittest tests.test_promotion_path_contract`. Expected: OK.

- [ ] **Step 5: Commit.**

```bash
git add references/migrate-retrofit.md tests/test_promotion_path_contract.py
git commit -m "Name five more blocks in migration's promotion path set"
```

### Task 2: Six contract fixtures and the test that opens the new test file

**Files:**
- Create: `tests/fixtures/contracts/0.1.0.md`, `0.6.0.md`, `0.7.0.md`, `0.8.0.md`, `0.9.0.md`, `0.10.0.md`
- Create: `tests/test_contract_upgrade.py`

**Interfaces:**
- Consumes: `status_action.parse_contract(text: str, default_branch: str) -> Contract` (`Contract.steps`, the `Contract.entry_branch` property) and `entry_branch(base, default_branch)` in `templates/validate-spine.py`, which reads `docs/agents/issue-tracker.md` at a git revision of the current directory.
- Produces, for every later task: `ROOT`, `FIXTURE_DIR`, `RENDERED`, `VALUES`, `fixture(version: str) -> str`, `fill(text: str) -> str` in `tests/test_contract_upgrade.py`.

- [ ] **Step 1: Write the failing test file.**

```python
"""Checks for the contract upgrade route.

The files under tests/fixtures/contracts/ are tracker contracts rendered from
templates/issue-tracker.linear.md at released revisions (RENDERED) with VALUES. They are
checked in because a CI checkout may be shallow. Never reformat them: the tests compare
them block by block.
"""

import importlib.util
import os
import pathlib
import re
import subprocess
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "templates"))

import status_action as sa  # noqa: E402

FIXTURE_DIR = ROOT / "tests/fixtures/contracts"
RENDERED = {"0.1.0": "56221d6", "0.6.0": "7a1ca00", "0.7.0": "f33f81f",
            "0.8.0": "73897a1", "0.9.0": "69ec8e5", "0.10.0": "3f21863"}
VALUES = {"TEAM_KEY": "ENG", "TEAM_ID": "team-uuid", "PROJECT_NAME": "Example",
          "PROJECT_ID": "project-uuid", "PROJECT_SHARED": "no", "EXTRA_PROJECTS": "none",
          "GITHUB_INTEGRATION": "true", "TEAM_PROPERTY": "linear-team",
          "PROJECT_PROPERTY": "none", "RELEASE_TRACKING": "off", "DEFAULT_BRANCH": "main"}


def fill(text):
    return re.sub(r"\{\{([A-Z_]+)\}\}", lambda m: VALUES[m[1]], text)


def fixture(version):
    return (FIXTURE_DIR / f"{version}.md").read_text()


class FixtureTest(unittest.TestCase):
    def test_the_rendered_contracts_are_checked_in(self):
        self.assertEqual(sorted(p.stem for p in FIXTURE_DIR.glob("*.md")), sorted(RENDERED))
        for version in RENDERED:
            self.assertNotIn("{{", fixture(version), version)

    def test_each_parses_to_a_one_row_path(self):
        for version in RENDERED:
            contract = sa.parse_contract(fixture(version), "main")
            self.assertEqual(len(contract.steps), 1, version)
            self.assertEqual(contract.entry_branch, "main", version)

    def test_the_spine_validator_reads_the_same_entry_branch(self):
        spec = importlib.util.spec_from_file_location("validate_spine", ROOT / "templates/validate-spine.py")
        validator = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(validator)
        self.addCleanup(os.chdir, os.getcwd())
        for version in RENDERED:
            with tempfile.TemporaryDirectory() as repo:
                target = pathlib.Path(repo, "docs/agents/issue-tracker.md")
                target.parent.mkdir(parents=True)
                target.write_text(fixture(version))
                for args in (["init", "-q"], ["add", "-A"],
                             ["-c", "user.email=t@example.com", "-c", "user.name=T", "commit", "-qm", "fixture"]):
                    subprocess.check_call(["git", *args], cwd=repo)
                os.chdir(repo)
                # A contract with the section names its first row; one without falls back to the default.
                expected = "main" if "## Promotion path" in fixture(version) else "trunk"
                self.assertEqual(validator.entry_branch("HEAD", "trunk"), expected, version)
                os.chdir(ROOT)


if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: Run it and see it fail.** `python3 -m unittest tests.test_contract_upgrade`. Expected: FAIL in `test_the_rendered_contracts_are_checked_in` (`[] != ['0.1.0', ...]`).

- [ ] **Step 3: Render the six fixtures.** Run once from the worktree root, in a clone with full history (`git cat-file -e 56221d6` must succeed):

```bash
python3 - <<'EOF'
import pathlib, re, subprocess, sys
sys.path.insert(0, "tests")
from test_contract_upgrade import FIXTURE_DIR, RENDERED, fill
FIXTURE_DIR.mkdir(parents=True, exist_ok=True)
for version, rev in RENDERED.items():
    raw = subprocess.run(["git", "show", f"{rev}:templates/issue-tracker.linear.md"],
                         capture_output=True, text=True, check=True).stdout
    (FIXTURE_DIR / f"{version}.md").write_text(fill(raw))
EOF
```

Expected line counts: 49, 209, 241, 247, 289, 299. Only `0.9.0.md` and `0.10.0.md` carry `## Promotion path`. Do not edit the files afterwards.

- [ ] **Step 4: Run the tests.** `python3 -m unittest tests.test_contract_upgrade`. Expected: OK, 3 tests. Then `git diff --check` after `git add -N tests/fixtures`: no output (the six revisions hold no trailing whitespace).

- [ ] **Step 5: Commit.**

```bash
git add tests/fixtures/contracts tests/test_contract_upgrade.py
git commit -m "Add six rendered contract fixtures and their one-row path test"
```

### Task 3: The lifecycle skill loses its version label

**Files:**
- Modify: `skills/linear-tracking/SKILL.md:44`
- Test: `tests/test_contract_upgrade.py`

**Interfaces:**
- Consumes: Task 2's test file.
- Produces: the sentence `a contract without it defines no to-spec parents`, which Task 6 indexes as a guard row.

- [ ] **Step 1: Add the failing test.**

```python
class LifecycleSkillTest(unittest.TestCase):
    def test_the_to_spec_guard_names_no_version(self):
        skill = (ROOT / "skills/linear-tracking/SKILL.md").read_text()
        self.assertNotIn("0.6.0 and earlier", skill)
        self.assertIn("a contract without it defines no to-spec parents", skill)
        self.assertIn("Whatever the contract's version", skill)
```

- [ ] **Step 2: Run it and see it fail** on the first assertion.

- [ ] **Step 3: Edit line 44.** Replace `a contract without it (0.6.0 and earlier) defines no to-spec parents` with `a contract without it defines no to-spec parents`. Nothing else on the line changes (decision 26). The retrofit reference's "a contract from 0.6.0 or earlier" (line 20) stays until Task 11.

- [ ] **Step 4: Run the whole suite.** `python3 -m unittest discover -s tests`. Expected: OK, 809 tests.

- [ ] **Step 5: Commit.**

```bash
git add skills/linear-tracking/SKILL.md tests/test_contract_upgrade.py
git commit -m "Drop the version label from the lifecycle skill's to-spec guard"
```

### Task 4: Release 0.11.1

**Files:**
- Modify: `.claude-plugin/plugin.json:3`, `.codex-plugin/plugin.json:3`, `.claude-plugin/marketplace.json:8` and `:15`, `CHANGELOG.md`

**Interfaces:** none.

- [ ] **Step 1: Check the number.** `git fetch origin` and read the manifests on `origin/main`. If the version is no longer 0.11.0, stop and ask your human partner (Question 2).

- [ ] **Step 2: Set `0.11.1`** in the four version fields. Leave `.agents/plugins/marketplace.json` as it is unless it carries a version.

- [ ] **Step 3: Changelog.** Rename `## Unreleased` to `## 0.11.1 (<merge date>)` and append one bullet: migration's promotion path set now names five blocks that 0.9.0 reworded (to-spec "Commit the spec file alone", "Repo links outlive branches", Retiring's "Reconcile the Deviations section", the Spine section's "Amend only at events", and the Team settings paragraph), and the lifecycle skill no longer describes a contract by plugin version.

- [ ] **Step 4: Verify.**

```bash
python3 -m unittest discover -s tests
git diff --check origin/main...HEAD
for f in .claude-plugin/plugin.json .claude-plugin/marketplace.json .codex-plugin/plugin.json .agents/plugins/marketplace.json; do python3 -m json.tool "$f" > /dev/null || echo "invalid: $f"; done
```

Expected: OK with 809 tests; no output from the other two.

- [ ] **Step 5: Behavior.** Promotion path scenario 14 (`tests/promotion-path-scenarios.md:28`) covers the path proposal and needs a team with a branch rule, so it needs a live Linear workspace. Run it in a scratch repository if one is available, starting from `tests/fixtures/contracts/0.8.0.md` as the installed contract, and check the manifest lists the five blocks. Otherwise report it as not run.

- [ ] **Step 6: Commit and open the pull request** when your human partner asks for it. Body per `.github/pull_request_template.md`; `Part of #25`; name which checks ran.

```bash
git add .claude-plugin/plugin.json .codex-plugin/plugin.json .claude-plugin/marketplace.json CHANGELOG.md
git commit -m "Release 0.11.1"
```

---

## Part 2: the redesign

Branch `brad/25-contract-upgrade-map`, cut from fresh `origin/main` after Part 1 has merged. Its pull request says `Fixes #25`.

If an existing test fails because it pins prose a task rewrote, and the task does not list that test as replaced, keep the phrase where the spec keeps the behavior; where it does not, stop and report the test to your human partner before changing it.

Every test below goes in `tests/test_contract_upgrade.py`, which gains, once, at the top:

```python
import collections, inspect, json   # beside the existing imports
sys.path.insert(0, str(ROOT / "scripts"))
import contract_upgrade as cu  # noqa: E402

TEMPLATE = ROOT / "templates/issue-tracker.linear.md"
SPINE = ROOT / "templates/spine-section.linear.md"
WAYFINDING = ROOT / "templates/wayfinding-section.linear.md"
SCRIPT = ROOT / "scripts/contract_upgrade.py"
CURRENT = fill(TEMPLATE.read_text())   # the contract a fresh setup writes today


def reference_text():
    return (ROOT / "references/contract-upgrade.md").read_text()


def run(*args):
    return subprocess.run([sys.executable, str(SCRIPT), *args], capture_output=True, text=True)
```

### Task 5: The splitter and the normaliser

**Files:**
- Create: `scripts/contract_upgrade.py`
- Test: `tests/test_contract_upgrade.py`

**Interfaces:**
- Consumes: the spec's "Terms" (block, label, section).
- Produces:

```python
@dataclass
class Block:
    kind: str            # "item" | "para" | "table" | "code" | "marker"
    label: str | None    # "Status flow"; "Team" on a `- Team: ...` line; "SPINE-SECTION" on a marker; else None
    text: str            # the block's own lines, line endings kept
    sep: str             # the blank lines that follow it
    @property
    def raw(self) -> str: ...            # text + sep

@dataclass
class Section:
    name: str                            # "(intro)" before the first "## "
    head: Block | None                   # the heading line with its blank lines; None for "(intro)"
    items: list["Block | Section"]       # blocks in file order; a "## " section also holds its "### " sections
    @property
    def raw(self) -> str: ...

def parse(text: str) -> list[Section]                 # "(intro)", then every "## " section
def walk(sections: list[Section]) -> Iterator[tuple[str, Block]]   # ("A > B", block) in file order
def name_of(block: Block) -> str                      # the label, or the first six words in double quotes
def normalise(text: str) -> str
def wording_hash(text: str) -> str                    # SHA-256 hex of normalise(text)
```

Rules the signatures do not settle:

- `"".join(s.raw for s in parse(text)) == text` for every input, with or without a final newline, with `\n` or `\r\n`.
- A list item's block runs to the next line that starts in column 0, so nested items and indented continuation lines travel with it; a blank line stays inside the item only when indented text follows.
- A fence (three backticks or three tildes) is one `code` block when it starts in column 0; no line inside any fence opens a section or a block.
- A label is the bold lead of a list item without its trailing `:` or `.`, or the text before the colon on an item that opens with a capitalised phrase of at most 40 characters and a colon. A paragraph that opens in bold has no label. A `<!-- NAME-SECTION` comment is a `marker` block labelled `NAME-SECTION`.
- `normalise` (decision 8): `\r\n` to `\n`; trailing whitespace off; outside fences, each line's list marker (`-`, `*`, `+`, `1.`, `2)`) becomes `- ` and each table line's cells are stripped, with a delimiter cell reduced to `---`; then every run of whitespace becomes one space. Quotes and backslash escapes are left alone.

- [ ] **Step 1: Write the failing tests.**

```python
def sections_of(path):
    return cu.parse(pathlib.Path(path).read_text())


def section(sections, name):
    return next(s for s in sections if s.name == name)


class SplitterTest(unittest.TestCase):
    def test_raw_text_round_trips(self):
        texts = [p.read_text() for p in (TEMPLATE, SPINE, WAYFINDING)] + [fixture(v) for v in RENDERED]
        texts += ["", "no final newline", "a\r\n\r\n- b\r\n  c\r\n", fixture("0.10.0").replace("\n", "\r\n")]
        for text in texts:
            self.assertEqual("".join(s.raw for s in cu.parse(text)), text)

    def test_section_names(self):
        self.assertEqual([s.name for s in sections_of(TEMPLATE)], [
            "(intro)", "Where issues live", "How to talk to Linear", "Triage labels",
            "Referencing and reading issues", "Publishing specs (to-spec)",
            "Publishing tickets (to-tickets)", "Working conventions (every session)",
            "Promotion path", "Completion scope and release stages", "PR review",
            "Recording deviations", "Retiring specs and plans", "If this file is not enough"])
        scope = section(sections_of(TEMPLATE), "Completion scope and release stages")
        self.assertEqual([s.name for s in scope.items if isinstance(s, cu.Section)], [
            "Stage mapping", "Entry evidence", "Closure route", "Feature pattern",
            "Team settings while release tracking is on"])

    def test_a_fence_opens_no_section_and_no_block(self):   # Review Focus 1
        path = section(sections_of(TEMPLATE), "Promotion path")
        blocks = [b for b in path.items if isinstance(b, cu.Block)]
        self.assertEqual([b.label for b in blocks if b.kind == "item"],
                         ["Status driver", "Also merged on this team", "Role statuses", "Secret store"])
        self.assertEqual(sum(b.kind == "code" for b in blocks), 1)

    def test_an_item_travels_with_its_nested_items(self):
        amend = next(b for _, b in cu.walk(sections_of(SPINE)) if b.label == "Amend only at events")
        for lead in ("**Spec approval.**", "**Plan retirement.**", "**Human request.**"):
            self.assertIn(lead, amend.text)

    def test_only_a_list_item_has_a_label(self):
        path = section(sections_of(TEMPLATE), "Promotion path")
        bold = next(b for b in path.items if isinstance(b, cu.Block) and b.text.startswith("**Status driver** is"))
        self.assertEqual((bold.kind, bold.label), ("para", None))
        self.assertEqual(cu.name_of(bold), '"**Status driver** is `linear` (the team\'s"')
        markers = [b.label for _, b in cu.walk(sections_of(TEMPLATE)) if b.kind == "marker"]
        self.assertEqual(markers, ["WAYFINDING-SECTION", "SPINE-SECTION"])

    def test_a_label_names_one_block_in_a_section(self):   # decision 37
        for path in (TEMPLATE, SPINE, WAYFINDING):
            seen = collections.Counter((name, b.label) for name, b in cu.walk(sections_of(path)) if b.label)
            self.assertEqual([key for key, n in seen.items() if n > 1], [], path)


class NormaliserTest(unittest.TestCase):
    def test_layout_compares_equal(self):   # Review Focus 2
        base = "- **Status flow:** one two three\n  four five\n"
        for variant in (base.replace("\n", "\r\n"), "* **Status flow:** one two three four five\n",
                        "- **Status flow:** one   two\n  three four\n  five   \n"):
            self.assertEqual(cu.normalise(variant), cu.normalise(base))
        self.assertEqual(cu.normalise("3. step\n"), cu.normalise("7) step\n"))
        self.assertEqual(cu.normalise("| a | b |\n|---|:---:|\n| 1 | 2 |\n"),
                         cu.normalise("|a|b|\n| ----- | ----- |\n|1|2|\n"))
        self.assertEqual(cu.wording_hash(base), cu.wording_hash(base.replace("\n", "\r\n")))

    def test_quotes_and_escapes_are_a_difference(self):
        self.assertNotEqual(cu.normalise('say "yes"'), cu.normalise("say “yes”"))
        self.assertNotEqual(cu.normalise("a_b"), cu.normalise("a\\_b"))
```

- [ ] **Step 2: Run and see them fail.** `python3 -m unittest tests.test_contract_upgrade`. Expected: ERROR, `No module named 'contract_upgrade'`.

- [ ] **Step 3: Implement** the dataclasses and the five functions in `scripts/contract_upgrade.py`, with a module docstring that says the file runs from the plugin and is never installed into a consuming repository. Start the file with `#!/usr/bin/env python3` and `from __future__ import annotations`.

- [ ] **Step 4: Run.** `python3 -m unittest tests.test_contract_upgrade`. Expected: OK.

- [ ] **Step 5: Commit.**

```bash
git add scripts/contract_upgrade.py tests/test_contract_upgrade.py
git commit -m "Add the contract splitter and normaliser"
```

### Task 6: The reference, the map, and its parser

**Files:**
- Create: `references/contract-upgrade.md`
- Modify: `references/cross-repo.md:186-207` (the clause table's second column), `scripts/contract_upgrade.py`
- Test: `tests/test_contract_upgrade.py`

**Interfaces:**
- Consumes: Task 5's `parse`, `walk`, `name_of`, `normalise`.
- Produces:

```python
PLUGIN = pathlib.Path(__file__).resolve().parents[1]
REFERENCE = PLUGIN / "references/contract-upgrade.md"
CLAUSES = PLUGIN / "references/cross-repo.md"

class MapError(Exception): ...

@dataclass(frozen=True)
class Row:
    kind: str; section: str; block: str; condition: str
    literal: str; phrase: str; vocabulary: str; note: str

@dataclass(frozen=True)
class FeatureSet:
    name: str; literal: str
    vocabulary: tuple[str, ...]          # terms; for cross-repository text, the twenty fixed phrases
    members: tuple[str, ...]             # block names as the reference writes them
    exempt: tuple[str, ...]
    section: str                         # the set's own section, "" when it has none

@dataclass(frozen=True)
class Map:
    rows: tuple[Row, ...]
    sets: tuple[FeatureSet, ...]
    def is_value_line(self, section: str, label: str | None) -> bool: ...
    def is_configured(self, section: str, block: Block) -> bool: ...
    def rows_for(self, section: str, name: str) -> list[str]: ...     # see Task 8 for the strings
    def phrases_for(self, section: str, name: str) -> list[str]: ...  # a decline row's phrase, then clause phrases

@dataclass(frozen=True)
class Templates:
    contract: str; spine: str; wayfinding: str
    @classmethod
    def current(cls) -> "Templates": ...

def load_map(reference: pathlib.Path = REFERENCE, clauses: pathlib.Path = CLAUSES) -> Map
def template_sections(templates: Templates | None = None) -> list[Section]   # the contract template with each section template standing in for its marker
def find(sections: list[Section], name: str) -> "Block | Section | None"
```

A block name is `` `<section> / <label>` `` or `` `<section> / "<opening words>"` ``; a section member is `` `## <name>` ``; a `###` section is `<## name> > <### name>`. `find` matches a label exactly, and quoted words against the start of the block's normalised text, with the list marker dropped and `**` marks dropped on both sides.

**What the reference holds**, in this order. Write it for an agent that reads it during migration and for a template author; copy rules from the spec, not from this plan.

1. `## Blocks`: the spec's "Terms" for block, unit, replaced run, label, section, template-origin, and the naming above.
2. `## The default rule`: decision 1, the table of decision 11 character for character, decisions 5, 9 and 12, and decision 32's rule that a set never overwrites a block in unknown wording.
3. `## The map`: one table with the header `| Kind | Section | Block | Condition | Decline literal | Phrase | Vocabulary | Note |`. Kind is one of `feature set`, `decline literal`, `value line`, `configured block`, `absence is valid`, `never rewrite`, `flagged`, `runtime guard`. One row for each item of the spec's "The map": 6 feature sets (Block holds the set's name), 3 decline-literal rows, 15 value lines, 3 configured blocks, 3 absence rows, 2 never-rewrite rows, 1 flagged row, 9 guard rows. Section and Block cells are plain text, without backticks; a literal or a phrase is in backticks, and a Vocabulary cell lists its terms in backticks, separated by commas. A feature-set row carries the set's literal, which appears nowhere else in the file, and names the set's own section where it has one (`Promotion path`, `Completion scope and release stages`, `Publishing specs (to-spec)`; empty for the other three). The two marker rows name the section the contract template has them in, `Retiring specs and plans`, with Block `WAYFINDING-SECTION` and `SPINE-SECTION`. A machine-read row's Note begins `machine-read`. What retrofit lines 13 and 17 say about where a value line goes and what it carries becomes that row's Note. The cross-repository row's Vocabulary cell reads `references/cross-repo.md`, "The edit set's clauses".
4. The nine guard rows. Section is `skills/linear-tracking/SKILL.md`; Phrase is the quoted text:
   - `a folder file under a contract without the routing paragraph`
   - `These ownership and terminal-state guards also qualify older contracts`
   - `even when an older contract lacks a PR review section`
   - `This repair rule qualifies an older contract's "never set them manually"`
   - `an older definition lacks that test`
   - `an older definition's "in the configured project" does not drop a parent`
   - `an older contract's "caught by title dedup" means`
   - `a contract without it defines no to-spec parents`
   - ``(`references/folder-projects.md` for an older contract)``
5. `## Feature sets`: one `### <set name>` per set, each with its condition, a `Members:` list and, where the spec gives one, an `Exempt:` list, one block name per bullet, taken from the spec's "Feature sets". Spell these members as: `` `Completion scope and release stages > Entry evidence / "| Stage | Entry evidence |"` ``; `` `(intro) / "Issues for this repo live in Linear"` ``; `` `How to talk to Linear / "Neither, or Linear unreachable mid-task"` ``; `` `Retiring specs and plans / "Delete the spec file and the plan file"` `` and `` `Retiring specs and plans / "Commit the deletions and the ledger row together"` `` (the to-spec binding's "steps 5 and 6"). The promotion path set has 16 members and 3 exemptions: the spec's 11, and five more that 0.9.0 reworded or added for a multi-row path, that Part 1 named in line 39's list, and that your human partner made members on 2026-12-11. Spell the five as: `` `Publishing specs (to-spec) / "A to-spec parent is"` `` (the spelling the other sets that list it use); `` `Completion scope and release stages > Entry evidence / "A release-scope issue's description carries"` ``; `` `Completion scope and release stages > Entry evidence / "A deployment record that is also"` ``; `` `Completion scope and release stages > Closure route / "An implementation PR that merges"` ``; `` `Completion scope and release stages > Feature pattern / "A feature parent carries the release scope"` ``. None of the five uses the set's vocabulary, as `Team settings while release tracking is on / "Required, reported by setup"` does not. The cross-repository set has 19 members.
6. `## A hand-rolled Spine section`: decision 38, naming its three insertions by their text: the merge-gate wording (`only on GitHub Enterprise`), the two `for this repository` phrases after `orient-spine` and after `amend-spine`, and clause 20 (`leaves a member ticket's file list and its SPINE-TODO lines alone`).
7. `## For template authors`: the spec's "Template authors" paragraph, the `record-wordings` command, and the rule that a block's wording must be valid for every configuration (decision 16).

**The clause table in `references/cross-repo.md`.** Rename the second column to `Block` and write each cell as a block name in the form above, from the spec's cross-repository member list (clause 1 is `` `Where issues live / Children follow their parent` ``, and so on to clause 20, `` `Spine / Amend only at events` ``). The other three columns do not change by a character. The paragraph and bullets above the table change in Task 12.

- [ ] **Step 1: Write the failing tests.**

```python
class MapTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.map = cu.load_map()
        cls.template = cu.template_sections()                       # section templates in place of the markers
        cls.plain = cu.parse(cu.Templates.current().contract)       # the markers themselves

    def test_row_kinds(self):
        kinds = collections.Counter(r.kind for r in self.map.rows)
        self.assertEqual(dict(kinds), {"feature set": 6, "decline literal": 3, "value line": 15,
                                       "configured block": 3, "absence is valid": 3, "never rewrite": 2,
                                       "flagged": 1, "runtime guard": 9})

    def test_set_names_literals_and_members(self):
        self.assertEqual({s.name: s.literal for s in self.map.sets}, {
            "promotion path text": "SYNC-TODO: promotion path not configured",
            "completion scope text": "SYNC-TODO: completion scope section not installed",
            "to-spec binding": "SYNC-TODO: to-spec binding not installed",
            "target repository text": "SYNC-TODO: target repository text not installed",
            "folder project text": "SYNC-TODO: folder project text not installed",
            "cross-repository text": "SYNC-TODO: cross-repository text not installed"})
        sets = {s.name: s for s in self.map.sets}
        self.assertEqual((len(sets["promotion path text"].members), len(sets["promotion path text"].exempt)), (16, 3))
        self.assertEqual(len(sets["cross-repository text"].members), 19)
        self.assertEqual(len(sets["cross-repository text"].vocabulary), 20)
        self.assertEqual(sets["promotion path text"].vocabulary, ("entry branch", "entry step"))
        self.assertEqual(sets["folder project text"].vocabulary, ("**Which project a new item goes to.**",))
        for name in ("completion scope text", "to-spec binding", "target repository text"):
            self.assertEqual(sets[name].vocabulary, ())

    def test_decline_literal_rows(self):
        rows = {(r.section, r.block): (r.literal, r.phrase) for r in self.map.rows if r.kind == "decline literal"}
        self.assertEqual(rows, {
            ("PR review", ""): ("SYNC-TODO: PR review contract guidance not upgraded", ""),
            ("Working conventions (every session)", "Status flow"):
                ("SYNC-TODO: status flow repair sentence not installed", "Status repaired to"),
            ("Spine", "Amend only at events"):
                ("SYNC-TODO: spine merge-gate guidance not upgraded", "only on GitHub Enterprise")})

    def test_value_line_rows(self):
        lines = collections.Counter(r.section for r in self.map.rows if r.kind == "value line")
        self.assertEqual(dict(lines), {"Where issues live": 6, "Promotion path": 5,
                                       "Completion scope and release stages": 1,
                                       "Completion scope and release stages > Stage mapping": 3})
        self.assertTrue(self.map.is_value_line("Where issues live", "Also works issues from"))
        self.assertFalse(self.map.is_value_line("Working conventions (every session)", "Status flow"))

    def test_every_row_names_something_the_templates_have(self):   # the spec's check 1
        for row in self.map.rows:
            if row.kind in ("decline literal", "value line", "configured block", "absence is valid"):
                name = f"{row.section} / {row.block}" if row.block else f"## {row.section}"
                if row.block == "Release record":
                    self.assertIn("- Release record:", section(self.template, "Promotion path").raw)
                else:
                    self.assertIsNotNone(cu.find(self.template, name) or cu.find(self.plain, name), name)
        for s in self.map.sets:
            for name in s.members + s.exempt:
                self.assertIsNotNone(cu.find(self.template, name), f"{s.name}: {name}")

    def test_vocabulary_is_covered(self):   # the spec's check 2
        for s in self.map.sets:
            listed = {id(cu.find(self.template, name)) for name in s.members + s.exempt}
            for where, block in cu.walk(self.template):
                if s.section and where.split(" > ")[0] == s.section:
                    continue
                text = cu.normalise(block.text).lower()
                if any(cu.normalise(term).lower() in text for term in s.vocabulary):
                    self.assertIn(id(block), listed, f"{s.name}: {where} / {cu.name_of(block)}")

    def test_machine_read_labels_have_rows(self):   # the spec's check 3
        source = "".join(inspect.getsource(f) for f in (sa.parse_contract, sa._shared, sa._path_steps, sa._roles))
        read = set(re.findall(r'(?:\.get\(|_id_pair\(\w+, |bullets\[)"([A-Z][A-Za-z ]+)"', source))
        self.assertEqual(len(read), 11)
        marked = {r.block for r in self.map.rows if r.kind == "value line" and r.note.startswith("machine-read")}
        self.assertEqual(read, marked)
        tables = [r for r in self.map.rows if r.kind == "configured block" and r.note.startswith("machine-read")]
        self.assertEqual(sorted(r.section for r in tables),
                         ["Completion scope and release stages > Stage mapping", "Promotion path"])

    def test_guard_phrases_are_in_the_lifecycle_skill(self):   # decision 20
        skill = (ROOT / "skills/linear-tracking/SKILL.md").read_text()
        for row in self.map.rows:
            if row.kind == "runtime guard":
                self.assertEqual(skill.count(row.phrase), 1, row.phrase)

    def test_cross_repository_clauses_name_their_blocks(self):
        table = (ROOT / "references/cross-repo.md").read_text().split("## The edit set's clauses")[1]
        cells = re.findall(r"(?m)^\| (\d+) \| `([^`]+)` \|", table)
        self.assertEqual([int(n) for n, _ in cells], list(range(1, 21)))
        members = set(next(s for s in self.map.sets if s.name == "cross-repository text").members)
        for _, name in cells:
            self.assertIn(name, members)
            self.assertIsNotNone(cu.find(self.template, name), name)

    def test_hand_rolled_spine_insertions_are_listed(self):   # decision 38
        body = reference_text().split("## A hand-rolled Spine section")[1].split("\n## ")[0]
        for phrase in ("only on GitHub Enterprise", "for this repository",
                       "leaves a member ticket's file list and its SPINE-TODO lines alone"):
            self.assertIn(phrase, body)

    def test_a_row_that_names_nothing_fails_to_load(self):
        with tempfile.TemporaryDirectory() as tmp:
            broken = pathlib.Path(tmp, "map.md")
            text = reference_text()
            self.assertIn("| Status flow |", text)
            broken.write_text(text.replace("| Status flow |", "| Status flo |", 1))
            with self.assertRaises(cu.MapError):
                cu.load_map(broken)
```

- [ ] **Step 2: Run and see them fail** (`AttributeError: module 'contract_upgrade' has no attribute 'load_map'`).

- [ ] **Step 3: Write `references/contract-upgrade.md`** as laid out above, and edit the clause table.

- [ ] **Step 4: Implement** `Row`, `FeatureSet`, `Map`, `Templates`, `load_map`, `template_sections`, `find`. `load_map` raises `MapError` when the table or a member list cannot be read, or when a row or member names nothing in the current templates.

- [ ] **Step 5: Run the suite.** `python3 -m unittest discover -s tests`. Expected: OK. `tests/test_cross_repo_contract.py` still passes: it reads the phrases, which did not change.

- [ ] **Step 6: Commit.**

```bash
git add references/contract-upgrade.md references/cross-repo.md scripts/contract_upgrade.py tests/test_contract_upgrade.py
git commit -m "Add the contract upgrade reference, its map and the map parser"
```

### Task 7: Known wordings

**Files:**
- Create: `scripts/known-wordings.txt`
- Modify: `scripts/contract_upgrade.py`, `AGENTS.md:21` (a new bullet after it)
- Test: `tests/test_contract_upgrade.py`

**Interfaces:**
- Consumes: `parse`, `walk`, `wording_hash`, `Map.is_value_line`.
- Produces:

```python
KNOWN = PLUGIN / "scripts/known-wordings.txt"
def load_known(path: pathlib.Path = KNOWN) -> frozenset[str]
def record_wordings(path: pathlib.Path = KNOWN, history: bool = False) -> int   # hashes appended
def main(argv: list[str] | None = None) -> int     # here: `record-wordings [--history]`
```

The list is one lower-case SHA-256 per line, no comments, new hashes appended at the end in template order. A value line is never listed. With `history=True` the function also walks `git log --reverse --format=%H -- <path>` for each of the three templates and hashes every revision's blocks; it raises when `git rev-parse --is-shallow-repository` prints `true`.

- [ ] **Step 1: Write the failing tests.**

```python
class KnownWordingsTest(unittest.TestCase):
    def listed(self, text):
        known, upgrade_map = cu.load_known(), cu.load_map()
        return [(where, cu.name_of(b)) for where, b in cu.walk(cu.parse(text))
                if not upgrade_map.is_value_line(where, b.label) and cu.wording_hash(b.text) not in known]

    def test_every_current_block_is_listed(self):
        for path in (TEMPLATE, SPINE, WAYFINDING):
            self.assertEqual(self.listed(path.read_text()), [], path)

    def test_every_fixture_block_is_listed(self):
        # A fixture is an old template with values filled; only blocks that carried a value differ.
        for version, rev in RENDERED.items():
            unknown = self.listed(fixture(version))
            self.assertEqual([n for n in unknown if n != ("Promotion path", '"| Step | Reached when |"')], [], version)

    def test_the_list_is_flat_and_has_no_repeats(self):
        lines = cu.KNOWN.read_text().splitlines()
        self.assertTrue(all(re.fullmatch(r"[0-9a-f]{64}", line) for line in lines))
        self.assertEqual(len(lines), len(set(lines)))

    def test_record_wordings_is_safe_to_rerun(self):
        with tempfile.TemporaryDirectory() as tmp:
            copy = pathlib.Path(tmp, "known.txt")
            copy.write_bytes(cu.KNOWN.read_bytes())
            self.assertEqual(cu.record_wordings(copy), 0)
            self.assertEqual(copy.read_bytes(), cu.KNOWN.read_bytes())
            empty = pathlib.Path(tmp, "empty.txt")
            empty.write_text("")
            self.assertGreater(cu.record_wordings(empty), 100)

    def test_agents_file_names_the_command(self):
        self.assertIn("After editing a template, run `python3 scripts/contract_upgrade.py record-wordings` and commit "
                      "`scripts/known-wordings.txt`; the test suite fails when a current block is missing from the list.",
                      (ROOT / "AGENTS.md").read_text())
```

- [ ] **Step 2: Run and see them fail.**

- [ ] **Step 3: Implement** `load_known`, `record_wordings` and the `record-wordings` command.

- [ ] **Step 4: Build the first list** in a full clone: `python3 scripts/contract_upgrade.py record-wordings --history`. Expect between 220 and 240 lines. The spec's 233 was a prototype's count at `2d09d94`, with a looser value-line rule; write the real count in the pull request and do not force it.

- [ ] **Step 5: Add the `AGENTS.md` line** as a third bullet under "Verify the affected behavior".

- [ ] **Step 6: Run** `python3 -m unittest tests.test_contract_upgrade`. Expected: OK. If `test_every_fixture_block_is_listed` names a block, the fixture's revision was not walked: check the clone is not shallow.

- [ ] **Step 7: Commit.**

```bash
git add scripts/known-wordings.txt scripts/contract_upgrade.py AGENTS.md tests/test_contract_upgrade.py
git commit -m "Record every wording the templates have had"
```

### Task 8: The differ and the `diff` command

**Files:**
- Modify: `scripts/contract_upgrade.py`
- Test: `tests/test_contract_upgrade.py`

**Interfaces:**
- Consumes: everything from Tasks 5 to 7.
- Produces:

```python
class NotAContract(Exception): ...

@dataclass
class Difference:
    id: str
    section: str                 # "Working conventions (every session)", "A > B" for a "###" section
    block: str | None            # name_of the template block (the installed one when dropped); None for a whole section
    kind: str                    # absent | differs | replaced-run | dropped
    wording: str | None          # known | unknown for the installed text; None when absent
    rows: list[str]
    added: int; removed: int     # words
    installed: str | None
    template: str | None         # None for a value line or a configured block
    lacks: list[str]

def differences(installed: str, *, templates: Templates | None = None,
                upgrade_map: Map | None = None, known: frozenset[str] | None = None) -> list[Difference]
```

`main` gains `diff <contract>`: prints `json.dumps([asdict(d) ...], indent=2)`, writes nothing, exits 0 whether or not there are differences. It exits 2, with the reason on stderr and nothing on stdout, when the file cannot be read, is not conformant (neither the `WAYFINDING-SECTION` marker nor any `##` heading of the contract template), or the map cannot be loaded.

Rules, each from the decision named:

- **The template side** is the contract template. A marker is looked for anywhere in the contract, by its label. Where the installed contract has a `## Spine` or `## Wayfinding operations` section that is template-origin (its opening block is a known wording, or it begins with the current section template's first sentence), the section template is compared with it. Where that section is hand-rolled, nothing inside it is compared. A marker is compared only while its section is absent: a present marker in an older wording is `differs`; an absent `SPINE-SECTION` marker is `absent`; an absent `WAYFINDING-SECTION` marker is never reported (decisions 3, 36, 38 and the map's absence rows).
- **Sections** pair by name. A template section the contract lacks is one `absent` difference with `block: None` and the whole section as `template` (decision 6). Its `rows` name every set whose own section it is, or that lists the section or a block inside it.
- **Blocks** pair inside their section (decision 7): by label first; the rest in document order by `difflib.SequenceMatcher(None, a_words, b_words, autojunk=False).ratio()` on words without the list marker, pairing only at `0.4` or above and never crossing an earlier pair. A value line (`Map.is_value_line`) and a configured block or its items (`Map.is_configured`) take no part in pairing on either side and are reported only when absent, with `template: None` (decisions 13 and 14). Order inside a section is never a difference (decision 9).
- **Classification** (decision 11): a pair equal after `normalise` is no difference. A pair that differs is `differs`, `known` or `unknown` by the installed block's hash. An unpaired template block is `absent`. An unpaired installed block in a known wording is `dropped`; in an unknown wording it is a local addition and is not in the output.
- **Replaced run:** adjacent `dropped` blocks that stand where adjacent `absent` blocks go are one `replaced-run` difference, `installed` and `template` holding each run joined, `block` naming the first template block.
- **`rows`:** `set: <set name>` for each set that lists the block; `literal: <the literal>` for a decline row on the block or its section; `value line`; `configured block`; `absence is valid`.
- **`lacks`:** the phrases of `Map.phrases_for` that the installed text does not hold, compared with every run of whitespace as one space; `[]` when there is no installed text.
- **`id`:** `<initials of the section's words outside parentheses>-<first two words of the block name>-<hash>`, lower case, non-alphanumerics dropped, where the hash is the first four hex digits of the SHA-256 of the section path, the block name, the installed raw text and the template raw text, joined by NUL. `(intro)` gives `intro`; a `###` section adds its own initials after a hyphen; a whole section uses `section` for the middle part, and so does a block whose two words leave nothing. On a clash inside one output, lengthen the hash until ids are unique.
- **Order:** the template's order; a dropped block follows the block it follows in the contract.

- [ ] **Step 1: Write the failing tests.**

```python
def by_block(found):
    return {(d.section, d.block): d for d in found}


def with_sections(text, spine=None, wayfinding=None):
    """Put a section where its marker is, as setup-spine and the wayfinding setup do."""
    for marker, body in (("<!-- SPINE-SECTION", spine), ("<!-- WAYFINDING-SECTION", wayfinding)):
        if body is not None:
            text = re.sub(rf"(?m)^{re.escape(marker)}.*\n", lambda m: body, text, count=1)
    return text



class DifferTest(unittest.TestCase):
    def test_the_current_template_has_no_differences(self):
        self.assertEqual(cu.differences(CURRENT), [])
        both = with_sections(CURRENT, SPINE.read_text(), WAYFINDING.read_text())
        self.assertEqual(cu.differences(both), [])
        self.assertEqual(cu.differences(both.replace("\n", "\r\n")), [])

    def test_a_rendered_fixture_holds_only_known_wordings(self):
        found = cu.differences(fixture("0.10.0"))
        self.assertTrue(found)
        self.assertFalse([d.block for d in found if d.wording == "unknown"])
        new = by_block(found)[("Publishing tickets (to-tickets)", "Tickets that land in another repository")]
        self.assertEqual((new.kind, new.wording, new.installed, new.removed), ("absent", None, None, 0))
        self.assertEqual(new.rows, ["set: cross-repository text"])
        self.assertEqual(len([d for d in found if d.template is not None]), 20)   # 18 set members and the two markers
        flow = by_block(found)[("Working conventions (every session)", "Status flow")]
        self.assertEqual((flow.kind, flow.wording), ("differs", "known"))
        self.assertTrue({"set: promotion path text", "set: completion scope text", "set: cross-repository text",
                         "literal: SYNC-TODO: status flow repair sentence not installed"} <= set(flow.rows))
        self.assertEqual(flow.lacks, ["under a cross-repository parent a PR names its own issue and nothing else"])

    def test_an_absent_section_is_one_unit(self):
        found = cu.differences(fixture("0.1.0"))
        scope = [d for d in found if d.section.startswith("Completion scope and release stages")]
        self.assertEqual([(d.block, d.kind) for d in scope], [(None, "absent")])
        self.assertTrue(scope[0].template.startswith("## Completion scope and release stages\n"))
        self.assertIn("### Closure route", scope[0].template)
        self.assertTrue({"set: completion scope text", "set: cross-repository text"} <= set(scope[0].rows))
        path = [d for d in found if d.section == "Promotion path"]
        self.assertEqual([(d.block, d.kind) for d in path], [(None, "absent")])
        self.assertIn("absence is valid", path[0].rows)

    def test_value_lines_and_configured_blocks_are_present_or_absent(self):
        found = cu.differences(fixture("0.7.0"))
        absent = {d.block for d in found if "value line" in d.rows}
        self.assertEqual(absent, {"Shared with other repositories", "Also works issues from", "Repository property"})
        self.assertTrue(all(d.kind == "absent" and d.template is None for d in found if "value line" in d.rows))
        renamed = fixture("0.10.0").replace("- Team: `ENG`", "- Team: `OPS`")
        renamed = renamed.replace("| `main` | the change has reached `main` |", "| `trunk` | the change has reached `trunk` |", 1)   # the fenced example holds the same row
        self.assertEqual(renamed.count("`OPS`") + renamed.count("`trunk`"), 3)
        self.assertEqual([d.id for d in cu.differences(renamed)], [d.id for d in cu.differences(fixture("0.10.0"))])

    def test_configured_items_are_left_out_of_pairing(self):   # decision 7; Review Focus 4
        text = CURRENT.replace("- (no overrides)\n", "- `needs-info`: `waiting`\n- Ask before closing.\n")
        self.assertEqual(cu.differences(text), [])

    def test_a_local_wording_is_shown_and_a_local_addition_is_not(self):   # Review Focus 4
        added = CURRENT.replace("- **Trust Linear, not memory", "- **House rule:** ask Dana first.\n- **Trust Linear, not memory", 1)
        self.assertNotEqual(added, CURRENT)
        self.assertEqual(cu.differences(added), [])
        edited = CURRENT.replace("**Repo links outlive branches:**", "**Repo links outlive branches:** Ask first.", 1)
        (only,) = cu.differences(edited)
        self.assertEqual((only.block, only.kind, only.wording), ("Repo links outlive branches", "differs", "unknown"))
        self.assertIn("Ask first.", only.installed)
        self.assertEqual(only.rows, ["set: promotion path text"])

    def test_labelled_blocks_pair_whatever_their_order(self):   # decisions 7 and 9
        work = section(cu.parse(CURRENT), "Working conventions (every session)")
        first, second = [b for b in work.items if isinstance(b, cu.Block)][:2]
        swapped = CURRENT.replace(first.raw + second.raw, second.raw + first.raw)
        self.assertNotEqual(swapped, CURRENT)
        self.assertEqual(cu.differences(swapped), [])

    def test_an_unlabelled_block_pairs_by_similarity(self):   # decision 7
        current = cu.Templates.current()
        opening = "Spec and plan files live in the repo only while their work is in flight"
        reworded = current.contract.replace(opening, "Spec and plan files stay in the repo only while their work is in flight", 1)
        (only,) = cu.differences(CURRENT, templates=cu.Templates(reworded, current.spine, current.wayfinding))
        self.assertEqual((only.section, only.kind, only.wording), ("Retiring specs and plans", "differs", "known"))
        self.assertEqual((only.added, only.removed), (1, 1))

    def test_a_dropped_block_and_a_replaced_run(self):
        current = cu.Templates.current()
        bullet = next(b for _, b in cu.walk(cu.parse(current.contract)) if b.label == "Trust Linear, not memory")
        without = cu.Templates(current.contract.replace(bullet.raw, ""), current.spine, current.wayfinding)
        (dropped,) = cu.differences(CURRENT, templates=without)
        self.assertEqual((dropped.kind, dropped.wording, dropped.template), ("dropped", "known", None))
        swapped = cu.Templates(current.contract.replace(bullet.raw, "- Entirely different words about nothing shared here.\n"),
                               current.spine, current.wayfinding)
        (run_,) = cu.differences(CURRENT, templates=swapped)
        self.assertEqual(run_.kind, "replaced-run")
        self.assertIn("Trust Linear, not memory", run_.installed)

    def test_nothing_inside_a_hand_rolled_section_is_proposed(self):   # decisions 3 and 38
        text = with_sections(fixture("0.10.0"),
                             spine="## Spine\n\nOur own spine rules.\n\n- **Amend only at events** by asking Dana.\n\n",
                             wayfinding="## Wayfinding operations\n\nOurs.\n\n### The map\n\n- One issue.\n\n")
        found = cu.differences(text)
        self.assertFalse([d for d in found if d.section.split(" > ")[0] in ("Spine", "Wayfinding operations")])
        self.assertFalse([d for d in found if d.block in ("SPINE-SECTION", "WAYFINDING-SECTION")])

    def test_a_template_origin_section_is_compared_by_block(self):
        before_rename = SPINE.read_text().replace("(bubblemech-spine plugin)", "(linear-tracking plugin)")
        self.assertNotEqual(before_rename, SPINE.read_text())
        (only,) = cu.differences(with_sections(CURRENT, spine=before_rename))
        self.assertEqual((only.section, only.block, only.kind, only.wording),
                         ("Spine", "Read it via orientation", "differs", "known"))

    def test_markers(self):
        bare = re.sub(r"(?m)^<!-- (SPINE|WAYFINDING)-SECTION.*\n\n", "", CURRENT)
        self.assertEqual([(d.block, d.kind) for d in cu.differences(bare)], [("SPINE-SECTION", "absent")])
        marker = {text: next(line for line in text.splitlines() if line.startswith("<!-- SPINE-SECTION"))
                  for text in (CURRENT, fixture("0.10.0"))}
        old = CURRENT.replace(marker[CURRENT], marker[fixture("0.10.0")])
        self.assertNotEqual(old, CURRENT)
        self.assertEqual([(d.block, d.kind, d.wording) for d in cu.differences(old)], [("SPINE-SECTION", "differs", "known")])

    def test_lacks_reads_through_hard_wrapping(self):   # Review Focus 2
        key = ("Working conventions (every session)", "Status flow")
        self.assertIn("Status repaired to", by_block(cu.differences(fixture("0.8.0")))[key].lacks)
        base = by_block(cu.differences(fixture("0.10.0")))[key]
        wrapped = fixture("0.10.0").replace(base.installed, base.installed.replace("Status repaired to", "Status repaired\n  to"))
        self.assertNotEqual(wrapped, fixture("0.10.0"))
        flow = by_block(cu.differences(wrapped))[key]
        self.assertEqual(flow.wording, "known")
        self.assertNotIn("Status repaired to", flow.lacks)

    def test_an_id_follows_both_texts(self):
        found = cu.differences(fixture("0.10.0"))
        ids = [d.id for d in found]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertTrue(all(re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*-[0-9a-f]{4,}", i) for i in ids))
        flow = by_block(found)[("Working conventions (every session)", "Status flow")]
        self.assertTrue(flow.id.startswith("wc-status-flow-"))
        self.assertEqual(flow.id, by_block(cu.differences(fixture("0.10.0")))[("Working conventions (every session)", "Status flow")].id)
        edited = fixture("0.10.0").replace(flow.installed, flow.installed.replace(" the ", " that ", 1))
        self.assertNotIn(flow.id, [d.id for d in cu.differences(edited)])


class CliDiffTest(unittest.TestCase):
    def test_diff_prints_json_and_writes_nothing(self):
        with tempfile.TemporaryDirectory() as tmp:
            contract = pathlib.Path(tmp, "issue-tracker.md")
            contract.write_text(fixture("0.9.0"))
            result = run("diff", str(contract))
            self.assertEqual(result.returncode, 0, result.stderr)
            objects = json.loads(result.stdout)
            self.assertEqual(set(objects[0]), {"id", "section", "block", "kind", "wording", "rows",
                                               "added", "removed", "installed", "template", "lacks"})
            self.assertEqual(contract.read_text(), fixture("0.9.0"))

    def test_diff_refuses_what_is_not_a_contract(self):
        with tempfile.TemporaryDirectory() as tmp:
            other = pathlib.Path(tmp, "notes.md")
            other.write_text("# Notes\n\nNothing like a tracker contract.\n")
            for target in (other, pathlib.Path(tmp, "missing.md")):
                result = run("diff", str(target))
                self.assertEqual((result.returncode, result.stdout), (2, ""))
                self.assertTrue(result.stderr.strip())
```

If a fixture expectation above fails because a wording differs from what this plan assumed (for example the Trust Linear bullet's lead), fix the test's anchor text to the template's real words; do not change the rule under test.

- [ ] **Step 2: Run and see them fail.**

- [ ] **Step 3: Implement** `Difference`, `differences`, `NotAContract` and the `diff` command. The pairing of unlabelled blocks is the one algorithm the tests do not determine: fill a table `best[i][j]` from the end, where pairing `a[i]` with `b[j]` is allowed only at similarity `0.4` or above and scores `best[i+1][j+1] + similarity`, against skipping either side; then read the pairs back from the start, preferring a pair, then a skip on the installed side.

- [ ] **Step 4: Run** `python3 -m unittest tests.test_contract_upgrade`. Expected: OK.

- [ ] **Step 5: Commit.**

```bash
git add scripts/contract_upgrade.py tests/test_contract_upgrade.py
git commit -m "Compare an installed contract with the templates block by block"
```

### Task 9: `apply`

**Files:**
- Modify: `scripts/contract_upgrade.py`
- Test: `tests/test_contract_upgrade.py`

**Interfaces:**
- Consumes: `differences`.
- Produces:

```python
class StaleIds(Exception):
    ids: list[str]               # the approved ids that do not resolve, in the order given

@dataclass
class Applied:
    text: str
    written: list[str]           # ids written, in the order given
    agent: list[str]             # approved ids the agent writes (value lines, configured blocks), in the order given
    placeholders: list[str]      # names of every {{PLACEHOLDER}} in what was written, sorted, no repeats

def apply_ids(installed: str, ids: Sequence[str], **kwargs) -> Applied   # kwargs as differences takes
```

`main` gains `apply <contract> --ids <id> [<id> ...]` (ids separated by spaces or commas; none is allowed). It recomputes the differences, writes the file only when every id resolves, prints `{"written": [...], "agent": [...], "placeholders": [...]}` and exits 0. When an id does not resolve it writes nothing, names the ids on stderr and exits 3. Exit 2 is as for `diff`.

How a unit is written:

- `differs`: the block's text becomes the template's; its own separator stays.
- `absent` block: inserted after the installed partner of the nearest earlier template block of that section that has one, else straight after the section's heading; it brings the template's separator.
- `absent` section: inserted before the next template section the contract already has, else at the end of the file (decision 6).
- `dropped`: the block and its separator go. `replaced-run`: the installed run goes and the template run takes its place.
- Everything not approved stays byte for byte, line endings included. The file is written with the line ending it already uses.

- [ ] **Step 1: Write the failing tests.**

```python
def proposals(text):
    """What migration proposes by default: everything but a section whose absence is valid."""
    return [d for d in cu.differences(text) if not (d.block is None and "absence is valid" in d.rows)]


class ApplyTest(unittest.TestCase):
    def test_no_ids_is_byte_identical(self):   # the spec's check 6
        for version in RENDERED:
            for text in (fixture(version), fixture(version).replace("\n", "\r\n"), fixture(version).rstrip("\n")):
                self.assertEqual(cu.apply_ids(text, []).text, text)

    def test_the_round_trip_reaches_the_current_template(self):   # the spec's checks 4 and 5
        upgrade_map = cu.load_map()
        for version in RENDERED:
            installed = fixture(version)
            applied = cu.apply_ids(installed, [d.id for d in proposals(installed)])
            text = fill(applied.text)
            self.assertEqual([d for d in proposals(text) if d.template is not None], [], version)
            self.assertNotIn("\n\n\n", text, version)
            for where, block in cu.walk(cu.parse(installed)):
                if upgrade_map.is_value_line(where, block.label):
                    self.assertIn(block.text, text, f"{version}: {block.label}")
            contract = sa.parse_contract(text, "main")
            self.assertEqual((len(contract.steps), contract.entry_branch), (1, "main"), version)

    def test_unapproved_blocks_stay_byte_for_byte(self):
        installed = fixture("0.8.0")
        one = by_block(cu.differences(installed))[("Working conventions (every session)", "Repo links outlive branches")]
        applied = cu.apply_ids(installed, [one.id])
        self.assertEqual(applied.written, [one.id])
        before = [b.raw for _, b in cu.walk(cu.parse(installed)) if b.label != "Repo links outlive branches"]
        after = [b.raw for _, b in cu.walk(cu.parse(applied.text)) if b.label != "Repo links outlive branches"]
        self.assertEqual(before, after)
        self.assertIn(one.template, applied.text)

    def test_an_absent_section_lands_where_the_template_has_it(self):
        installed = fixture("0.6.0")
        spec = next(d for d in cu.differences(installed) if d.section == "Publishing specs (to-spec)" and d.block is None)
        names = [s.name for s in cu.parse(cu.apply_ids(installed, [spec.id]).text)]
        self.assertEqual(names[names.index("Publishing specs (to-spec)") + 1], "Publishing tickets (to-tickets)")

    def test_a_written_section_reports_its_placeholders(self):   # Review Focus 3
        installed = fixture("0.1.0")
        scope = next(d for d in cu.differences(installed) if d.section == "Completion scope and release stages")
        applied = cu.apply_ids(installed, [scope.id])
        self.assertEqual(applied.placeholders, ["RELEASE_TRACKING"])
        value = next(d for d in cu.differences(fixture("0.7.0")) if d.block == "Repository property")
        left = cu.apply_ids(fixture("0.7.0"), [value.id])
        self.assertEqual((left.written, left.agent, left.text), ([], [value.id], fixture("0.7.0")))

    def test_a_changed_text_refuses(self):   # Review Focus 5
        installed = fixture("0.10.0")
        found = by_block(cu.differences(installed))
        flow = found[("Working conventions (every session)", "Status flow")]
        other = found[("Working conventions (every session)", "Completion")]
        edited = installed.replace(flow.installed, flow.installed.replace(" the ", " that ", 1))
        with self.assertRaises(cu.StaleIds) as caught:
            cu.apply_ids(edited, [other.id, flow.id, "nope-0000"])
        self.assertEqual(caught.exception.ids, [flow.id, "nope-0000"])

    def test_a_second_run_refuses(self):   # Review Focus 5
        with tempfile.TemporaryDirectory() as tmp:
            contract = pathlib.Path(tmp, "issue-tracker.md")
            contract.write_text(fixture("0.9.0"))
            ids = [d["id"] for d in json.loads(run("diff", str(contract)).stdout) if d["template"]][:3]
            first = run("apply", str(contract), "--ids", *ids)
            self.assertEqual((first.returncode, json.loads(first.stdout)["written"]), (0, ids))
            written = contract.read_bytes()
            second = run("apply", str(contract), "--ids", ",".join(ids))
            self.assertEqual(second.returncode, 3)
            for stale in ids:
                self.assertIn(stale, second.stderr)
            self.assertEqual(contract.read_bytes(), written)
            self.assertEqual(run("apply", str(contract), "--ids").returncode, 0)
            self.assertEqual(contract.read_bytes(), written)
```

- [ ] **Step 2: Run and see them fail.**

- [ ] **Step 3: Implement** `StaleIds`, `Applied`, `apply_ids` and the `apply` command.

- [ ] **Step 4: Run** `python3 -m unittest tests.test_contract_upgrade`. Expected: OK.

- [ ] **Step 5: Commit.**

```bash
git add scripts/contract_upgrade.py tests/test_contract_upgrade.py
git commit -m "Write approved contract units and refuse stale ids"
```

### Task 10: A set with a member in local wording

**Files:**
- Create: `tests/fixtures/contracts/0.10.0-local-status-flow.md`
- Test: `tests/test_contract_upgrade.py`

**Interfaces:**
- Consumes: `differences`, `apply_ids`, `Difference.rows`, `Difference.wording`, `Difference.lacks`.
- Produces: `set_ids(found, upgrade_map, name) -> list[str]` in the test file. It states, as code, the rule Task 11 writes into the skill: a set's approval covers its blocks in a known wording, and its own section when that section is absent. A member inside another absent section is written only when that section is approved in the same run (decision 17).

- [ ] **Step 1: Make the seventh fixture.** Copy `tests/fixtures/contracts/0.10.0.md` and change one thing: in the `**Status flow:**` bullet, insert the sentence ` Ask the release captain before moving anything.` after the bullet's first sentence. Keep `Status repaired to` in it.

- [ ] **Step 2: Write the failing tests,** and change `test_the_rendered_contracts_are_checked_in` to expect `sorted(RENDERED) + ["0.10.0-local-status-flow"]` sorted.

```python
def set_ids(found, upgrade_map, name):
    """The ids one set's approval covers."""
    own = next(s.section for s in upgrade_map.sets if s.name == name)
    return [d.id for d in found if f"set: {name}" in d.rows and d.wording != "unknown"
            and (d.block is not None or d.section == own)]


class SetTest(unittest.TestCase):
    def test_an_approved_set_leaves_a_local_member(self):   # decisions 32 and 33
        installed = fixture("0.10.0-local-status-flow")
        found = cu.differences(installed)
        members = [d for d in found if "set: cross-repository text" in d.rows]
        local = [d for d in members if d.wording == "unknown"]
        self.assertEqual([d.block for d in local], ["Status flow"])
        self.assertEqual(local[0].lacks, ["under a cross-repository parent a PR names its own issue and nothing else"])
        ids = set_ids(found, cu.load_map(), "cross-repository text")
        self.assertEqual(len(ids), len(members) - 1)
        applied = cu.apply_ids(installed, ids)
        self.assertIn(local[0].installed, applied.text)
        self.assertIn("**Tickets that land in another repository.**", applied.text)
        still = [d for d in cu.differences(applied.text) if "set: cross-repository text" in d.rows]
        self.assertEqual([(d.block, d.wording) for d in still if d.section != "Promotion path"], [("Status flow", "unknown")])

    def test_cross_repository_members_inside_an_absent_section(self):   # decisions 17 and 33
        found = cu.differences(fixture("0.6.0"))
        absent = {d.section: d.rows for d in found if d.block is None}
        self.assertIn("set: cross-repository text", absent["Publishing specs (to-spec)"])
        self.assertIn("set: to-spec binding", absent["Publishing specs (to-spec)"])
        self.assertTrue({"absence is valid", "set: promotion path text", "set: cross-repository text"} <= set(absent["Promotion path"]))
        self.assertFalse([d for d in found if d.block == "Finding and reading a spec parent"])
        to_spec = next(d for d in found if d.section == "Publishing specs (to-spec)")
        self.assertNotIn(to_spec.id, set_ids(found, cu.load_map(), "cross-repository text"))
        self.assertIn(to_spec.id, set_ids(found, cu.load_map(), "to-spec binding"))

    def test_a_set_is_installed_when_no_member_is_absent(self):
        def absent_members(version):
            return [d.block for d in cu.differences(fixture(version))
                    if "set: folder project text" in d.rows and d.kind == "absent"]
        self.assertEqual(absent_members("0.10.0"), [])
        self.assertIn("Stale-copy check", absent_members("0.8.0"))
```

- [ ] **Step 3: Run.** These should pass on Task 8's and 9's code. A failure is a defect there or in a member list in `references/contract-upgrade.md`: fix it at its source, not in this test.

- [ ] **Step 4: Commit.**

```bash
git add tests/fixtures/contracts/0.10.0-local-status-flow.md tests/test_contract_upgrade.py
git commit -m "Pin how an approved set treats a member in local wording"
```

### Task 11: Migration reads the map

**Files:**
- Modify: `references/migrate-retrofit.md` (lines 10 to 43, and 72), `skills/migrate-linear-tracking/SKILL.md` (lines 52, 61, 63 to 69, 90 to 96, 109, and the Report section at 133)
- Modify: `tests/test_promotion_path_contract.py`, `tests/test_completion_scope_contract.py`, `tests/test_folder_project_contract.py`, `tests/test_cross_repo_contract.py`
- Test: `tests/test_contract_upgrade.py`

**Interfaces:**
- Consumes: the two commands and their JSON; `references/contract-upgrade.md`.
- Produces: the skill text scenarios 19 and 41 exercise.

Trace an existing conformant contract and a hand-rolled one through both files before and after the edit; setup is untouched.

**`references/migrate-retrofit.md`.** Follow the spec's "Changed files" entry for it.

- Stay: the conformance test with its project-line and Team-line rewrites (line 10), the hand-rolled lane, `- Status Action:`, `- Landing order:`, `- Status Action files:`, `- Wayfinding closed-ness:`, the Promotion path item's detection (branch rules, the questions, `git ls-remote --symref <remote> HEAD`, `{{DEFAULT_BRANCH}}`), line 35's questions about release tracking and its status remaps, the merge skeleton, provisioning and backfill.
- Go, replaced by one paragraph that points at `references/contract-upgrade.md` and says the conformant lane's contract text is whatever `diff` reports: the routes on lines 13 to 35 (`Also works issues from`, `**Target-repository text.**`, `**Folder project text.**`, `**Cross-repository text.**` with its four sub-bullets, `Lifecycle text`, `Framework bindings`, `to-spec binding`, `Repository property`, `PR review`, `Completion scope`'s text routes), line 39's sentence list, line 43 (`Status flow repair`), line 10's derivation-note edit, line 11's marker proposal for a conformant contract, and line 72 (`Overlapping edit sets`), which decision 16 replaces for the conformant lane.
- The words "0.6.0 or earlier" leave the file.

**`skills/migrate-linear-tracking/SKILL.md`.**

- Inventory gains a paragraph, **Contract text, conformant lane**: run the `diff` command; the output is the list of contract-text differences; it writes nothing. When `python3` 3.10 or later is not available, report `SYNC-TODO: contract text not compared (python3 3.10 or later not found)`, continue with the items that are not contract text, and never fall back to comparing by eye and calling the contract current.
- Line 52, the `edits` family: the default rule in two sentences and a pointer to the reference; the agent still lists its value-line edits by name.
- Line 61: keeps the merge-gate edit, and its `SYNC-TODO: spine merge-gate guidance not upgraded` on a decline, for a hand-rolled Spine section, and adds the other two insertions of decision 38, each approved on its own: name `only on GitHub Enterprise`, the two `for this repository` phrases and clause 20. For a template-origin section it points at the map in `references/contract-upgrade.md`.
- Lines 63 to 69, the paragraph that opens `**Promotion path and status Action, every lane.**` (keep that opening): it stops naming the retrofit reference's Status flow repair item, which this task removes. Line 67's item reads the promotion path section with its feature set (`promotion path text` in `references/contract-upgrade.md`) and the Action, as one item. Line 69's bullet goes: the Status flow repair sentence now arrives with the Status flow block, a difference `diff` reports, and its decline literal is the map's.
- Confirm, lines 90 and 91: one line. One manifest line per difference; a feature set is one line that lists its blocks and names a member in unknown wording apart with both texts, and its approval covers its blocks in a known wording and its own section when absent, while a member inside another absent section is written only when that section is approved in the same run, which the line says before the vote (decision 17); a shared block's line names its other sets; all known-older updates sit under one confirmation with their ids so any can be excluded; a local customization shows both texts and defaults to keep; a hand merge is its own approved diff. Decline literals for contract text come from the map, not from this file.
- Confirm, line 92: keeps its sentence that a folder file never lands without the folder project text set, approved in this run or already installed, and adds that installed means `diff` reports no member of the set absent. Line 109 keeps its own copy of that rule.
- Confirm, line 95: validator and workflow file diffs keep their separate approval; in a template-origin Spine section the merge-gate wording arrives with any approved set that lists `Spine / Amend only at events`, and each such set's line says so (decision 34).
- Confirm, line 96: keeps the Action, the file replacements and the CODEOWNERS lines, with `SYNC-TODO: status Action not installed` and `SYNC-TODO: status Action files not refreshed`; the path section with its set and the Status flow repair sentence point at the map.
- Execute step 2, line 109: run the `apply` command with the approved ids; the sentence about applying the cross-repository set clause by clause goes. If `apply` names ids that no longer resolve, run `diff` again and return to Confirm for those lines. Then write the approved value lines and any approved hand merge, and replace every placeholder `apply` reports with its value from the contract values table: a contract never keeps an unfilled placeholder.
- Report: a declined row's literal is reported subject to its phrase (the difference's `lacks`); an approved set names each member it left in local wording; the three cross-repository lines stay word for word, with decision 33's triggers (`<section> not installed` from an absent section the set has members in, never for `## Promotion path` or a missing Spine section; `<clause> not placed` once for each phrase in `lacks` of a member left in local wording). The Report's own copy of `SYNC-TODO: to-spec binding not installed` (line 135) goes; the map holds that literal.

- [ ] **Step 1: Write the failing tests.**

```python
MIGRATE = ROOT / "skills/migrate-linear-tracking/SKILL.md"
RETROFIT = ROOT / "references/migrate-retrofit.md"
CONTRACT_TEXT_LITERALS = [
    "SYNC-TODO: target repository text not installed", "SYNC-TODO: folder project text not installed",
    "SYNC-TODO: completion scope section not installed", "SYNC-TODO: to-spec binding not installed",
    "SYNC-TODO: PR review contract guidance not upgraded", "SYNC-TODO: status flow repair sentence not installed",
    "SYNC-TODO: promotion path not configured", "SYNC-TODO: spine merge-gate guidance not upgraded"]


def part(text, start, end):
    return text[text.index(start):text.index(end)]


class MigrationSkillTest(unittest.TestCase):
    def setUp(self):
        self.skill = MIGRATE.read_text()
        self.inventory = part(self.skill, "## 2. Inventory", "## 3. Confirm")
        self.confirm = part(self.skill, "## 3. Confirm", "## 4. Execute")
        self.execute = part(self.skill, "## 4. Execute", "## 5. Report")
        self.report = part(self.skill, "## 5. Report", "## Common Mistakes")
        self.retrofit = RETROFIT.read_text()

    def test_inventory_runs_diff_and_execute_runs_apply(self):
        self.assertIn("python3 <plugin>/scripts/contract_upgrade.py diff docs/agents/issue-tracker.md", self.inventory)
        self.assertIn("python3 <plugin>/scripts/contract_upgrade.py apply docs/agents/issue-tracker.md --ids", self.execute)
        self.assertNotIn("clause by clause", self.skill)
        self.assertIn("return to Confirm", self.execute)

    def test_missing_interpreter_is_reported(self):
        self.assertEqual(self.skill.count("SYNC-TODO: contract text not compared (python3 3.10 or later not found)"), 1)
        self.assertIn("never fall back to comparing by eye", self.inventory)

    def test_confirm_points_at_the_map(self):
        self.assertIn("references/contract-upgrade.md", self.confirm)
        for literal in CONTRACT_TEXT_LITERALS[:-1]:
            self.assertNotIn(literal, self.skill, literal)
        self.assertEqual(self.skill.count(CONTRACT_TEXT_LITERALS[-1]), 1)   # the hand-rolled Spine lane keeps its own
        self.assertNotIn(CONTRACT_TEXT_LITERALS[-1], self.confirm)
        for literal in ("SYNC-TODO: status Action not installed", "SYNC-TODO: status Action files not refreshed"):
            self.assertEqual(self.confirm.count(literal), 1, literal)
        for phrase in ("defaults to keep", "one confirmation", "names its other sets", "merge-gate wording arrives with"):
            self.assertIn(phrase, self.confirm)

    def test_report_keeps_the_three_cross_repository_lines(self):
        for line in ("SYNC-TODO: cross-repository text not installed",
                     "SYNC-TODO: cross-repository text incomplete (<section> not installed)",
                     "SYNC-TODO: cross-repository text incomplete (<clause> not placed)"):
            self.assertEqual(self.report.count(line), 1, line)
        self.assertIn("left in local wording", self.report)

    def test_no_folder_file_without_its_set(self):
        self.assertIn("a folder file never lands without it", self.confirm)
        self.assertIn("no member of the set absent", self.confirm)

    def test_hand_rolled_spine_keeps_its_insertions(self):   # decision 38
        body = part(self.skill, "**Spine merge gate, when a spine exists.**", "**Promotion path and status Action, every lane.**")
        for phrase in ("hand-rolled", "only on GitHub Enterprise", "for this repository", "references/contract-upgrade.md"):
            self.assertIn(phrase, body)

    def test_written_sections_keep_no_placeholder(self):   # Review Focus 3
        self.assertIn("a contract never keeps an unfilled placeholder", self.execute)

    def test_retrofit_keeps_no_contract_text_route(self):
        for gone in ("- Lifecycle text:", "- Framework bindings:", "- to-spec binding:", "- Repository property:",
                     "- PR review:", "- Status flow repair:", "**Target-repository text.**", "**Folder project text.**",
                     "**Cross-repository text.**", "**Overlapping edit sets:**", "0.6.0 or earlier", "retirement trigger"):
            self.assertNotIn(gone, self.retrofit, gone)
        for literal in CONTRACT_TEXT_LITERALS:
            self.assertNotIn(literal, self.retrofit, literal)
            if literal != CONTRACT_TEXT_LITERALS[-1]:
                self.assertEqual(reference_text().count(literal), 1, literal)
        for kept in ("- Status Action:", "- Landing order:", "- Status Action files:", "- Wayfinding closed-ness:",
                     "- Promotion path:", "branch-specific merge rule", "{{DEFAULT_BRANCH}}", "references/contract-upgrade.md"):
            self.assertIn(kept, self.retrofit, kept)
```

- [ ] **Step 2: Run and see them fail.**

- [ ] **Step 3: Rewrite the two files** as listed above.

- [ ] **Step 4: Replace the old tests** (decision 30). Delete these, and nothing else:

| File | Removed | Its place is taken by |
|---|---|---|
| `tests/test_promotion_path_contract.py` | `MigrationTest.test_path_proposal_comes_with_sentence_set_and_action` | `test_set_names_literals_and_members` |
| | `MigrationTest.test_status_flow_repair_sentence_is_its_own_item` | `test_decline_literal_rows` |
| | `MigrationTest.test_declines_have_distinct_sync_todos` | `test_confirm_points_at_the_map` |
| `tests/test_folder_project_contract.py` | `MigrationTest.test_two_named_edit_sets` | `test_set_names_literals_and_members` |
| | `MigrationTest.test_extras_edit_carries_the_line_alone` | `test_value_line_rows` |
| | `MigrationTest.test_never_a_folder_file_without_its_edit_set` | `test_no_folder_file_without_its_set` |
| | `MigrationTest.test_skill` | `test_confirm_points_at_the_map` |
| `tests/test_cross_repo_contract.py` | `MigrationTest.test_named_set_and_detection` | `test_set_names_literals_and_members` |
| | `MigrationTest.test_three_report_lines_in_both_files` | `test_report_keeps_the_three_cross_repository_lines` |
| | `MigrationTest.test_prerequisites_older_wording_and_overlap` | `test_an_approved_set_leaves_a_local_member` |
| | `MigrationTest.test_promotion_path_is_not_added_by_the_set` | `test_cross_repository_members_inside_an_absent_section` |
| | `MigrationTest.test_confirm_and_report` | `test_report_keeps_the_three_cross_repository_lines` |

In `tests/test_completion_scope_contract.py`, `test_setup_and_migration_opt_in` (lines 144 and 145): read `references/contract-upgrade.md` in place of the retrofit reference for `SYNC-TODO: completion scope section not installed`. Every other test in that file stays, and so does `test_setup_asks_nothing_new` in `tests/test_cross_repo_contract.py`.

- [ ] **Step 5: Run the suite.** `python3 -m unittest discover -s tests`. Expected: the scenario tag tests fail, naming removed tests (Task 12 retags them); everything else passes. For any other failure, follow the rule at the top of Part 2.

- [ ] **Step 6: Commit.**

```bash
git add references/migrate-retrofit.md skills/migrate-linear-tracking/SKILL.md tests
git commit -m "Point migration's contract-text route at the upgrade map"
```

### Task 12: The clause list's prose, the docs, the scenarios, and the earlier specs

**Files:**
- Modify: `references/cross-repo.md:179-184`
- Modify: `tests/README.md` (the "Unit tests" paragraph at line 5, item 19 at line 44, a new item 41), `docs/guide.md` (the "Repository layout" table), `CONTRIBUTING.md` (the path table at line 14)
- Modify: `tests/cross-repo-scenarios.md:156-160`, `tests/folder-project-scenarios.md:62-65`, `tests/promotion-path-scenarios.md:28`, `tests/target-repo-scenarios.md:36` (its `unit: test_skill` tag names a removed test)
- Modify: `tests/test_target_repo_contract.py:225`
- Modify: `docs/specs/2026-12-05-cross-repo-parents-and-home-sweep-design.md`, `docs/specs/2026-11-28-target-repo-and-folder-projects-design.md` (the Status line only)
- Test: `tests/test_contract_upgrade.py`

**Interfaces:** consumes the test names of Tasks 6 to 11.

- [ ] **Step 1: Write the failing tests.**

```python
class PackagingTest(unittest.TestCase):
    def test_docs_name_the_reference_and_the_script(self):
        guide = (ROOT / "docs/guide.md").read_text()
        for name in ("`references/contract-upgrade.md`", "`scripts/contract_upgrade.py`", "`scripts/known-wordings.txt`"):
            self.assertIn(name, guide)
        self.assertIn("| `scripts/` |", (ROOT / "CONTRIBUTING.md").read_text())
        self.assertIn("test_contract_upgrade.py", (ROOT / "tests/README.md").read_text())

    def test_the_acceptance_list_has_scenario_41(self):
        testing = (ROOT / "tests/README.md").read_text()
        nineteen = next(line for line in testing.splitlines() if line.startswith("19. "))
        self.assertIn("references/contract-upgrade.md", nineteen)
        self.assertNotIn("framework-binding bullets", nineteen)
        last = next(line for line in testing.splitlines() if line.startswith("41. "))
        for phrase in ("record-wordings", "one", "nothing else"):
            self.assertIn(phrase, last)

    def test_the_clause_list_points_at_the_map(self):
        body = (ROOT / "references/cross-repo.md").read_text().split("## The edit set's clauses")[1]
        opening = body.split("\n| # |")[0]
        self.assertIn("references/contract-upgrade.md", opening)
        self.assertNotIn("references/migrate-retrofit.md", opening)
        self.assertIn("left in local wording", opening)
        for line in ("SYNC-TODO: cross-repository text not installed",
                     "SYNC-TODO: cross-repository text incomplete (<section> not installed)",
                     "SYNC-TODO: cross-repository text incomplete (<clause> not placed)"):
            self.assertIn(line, opening)

    def test_earlier_specs_are_annotated_not_rewritten(self):
        for path in ("docs/specs/2026-12-05-cross-repo-parents-and-home-sweep-design.md",
                     "docs/specs/2026-11-28-target-repo-and-folder-projects-design.md"):
            status = next(l for l in (ROOT / path).read_text().splitlines() if l.startswith(("**Status:**", "Status:")))
            self.assertIn("2026-12-08-contract-upgrade-map-design.md", status, path)

    def test_no_dashes_in_new_files(self):
        for path in ("references/contract-upgrade.md", "scripts/contract_upgrade.py", "tests/test_contract_upgrade.py"):
            text = (ROOT / path).read_text()
            self.assertNotIn(chr(0x2014), text, path)
            self.assertNotIn(chr(0x2013), text, path)
```

- [ ] **Step 2: `references/cross-repo.md`.** Rewrite line 179 so it names `references/contract-upgrade.md` in place of the retrofit reference, says migration reads the set's state from `diff`, and says the audit, not migration, finds the set by its opening words. Restate the bullets on lines 181 to 184 by block: a member whose section is not installed is left out, with the `<section> not installed` line; a member left in local wording is reported once for each fixed phrase it lacks, with the `<clause> not placed` line; a declined set leaves its line; clauses 14 and 20 keep their exceptions. No fixed phrase changes.

- [ ] **Step 3: `tests/README.md`.** Reword item 19 to the default rule: upgrade a conformant contract and verify the manifest proposes each block the contract lacks or holds in an older template wording, each with its exact diff; groups the feature sets one line each; shows a block in a wording no template had beside the template's text with keep as the default; shows nothing for text the contract added; leaves a hand-rolled Spine or Wayfinding operations section alone; and still proposes the `AGENTS.md` pointer and the items that are not contract text separately. Point at `references/contract-upgrade.md` for the rule. Append item 41 (decision 27): in a scratch copy of the plugin, reword one block of `templates/issue-tracker.linear.md` and run `python3 scripts/contract_upgrade.py record-wordings`; migrate, from that copy, a contract rendered before the change; verify the manifest proposes that one block as an update and nothing else from the contract text; approve it and verify with `git diff` that only that block changed. Name `tests/test_contract_upgrade.py` and what it covers in the "Unit tests" paragraph.

- [ ] **Step 4: `docs/guide.md` and `CONTRIBUTING.md`.** Add table rows for `references/contract-upgrade.md` (after the `references/cross-repo.md` row), and for `scripts/contract_upgrade.py`, `scripts/known-wordings.txt` (after the last `templates/` row; those rows are not contiguous). Add `| `scripts/` | Tools that run from the plugin and are never installed into a consuming repository. |` to the path table in `CONTRIBUTING.md`.

- [ ] **Step 5: Scenarios.** In each scenario file, replace every `unit:` tag that names a test removed in Task 11 with the test in the right-hand column of that task's table. Restate cross-repository scenarios 112 to 116 by block: "every clause installed" becomes every member block written; scenario 115's setup becomes a contract without the `## Publishing specs (to-spec)` section, with no version number; scenario 116 becomes a Status flow bullet in local wording, kept, with `SYNC-TODO: cross-repository text incomplete (<clause> not placed)` for the phrase it lacks, tagged `unit: test_an_approved_set_leaves_a_local_member`.

- [ ] **Step 6: The count.** `tests/test_target_repo_contract.py:225`: `list(range(1, 41))` becomes `list(range(1, 42))`.

- [ ] **Step 7: The two earlier specs.** Append to each Status line one sentence naming `docs/specs/2026-12-08-contract-upgrade-map-design.md` and what it supersedes: for the cross-repository parents spec, decision 19's clause-by-clause proposal and placement; for the target repository and folder projects spec, sentence-level replacement and per-clause approval inside a shared bullet. Change nothing else in either file.

- [ ] **Step 8: Run the suite.** `python3 -m unittest discover -s tests`. Expected: OK.

- [ ] **Step 9: Commit.**

```bash
git add references/cross-repo.md tests docs/guide.md docs/specs CONTRIBUTING.md
git commit -m "Update the docs, scenarios and earlier specs for the upgrade map"
```

### Task 13: Release, verification, and the records

**Files:**
- Modify: `.claude-plugin/plugin.json`, `.codex-plugin/plugin.json`, `.claude-plugin/marketplace.json` (two fields), `CHANGELOG.md`, `tests/test_promotion_path_contract.py` (the version string in `test_manifests_parse_and_read_the_release_version`)
- Create: `tests/contract-upgrade-validation.md`

**Interfaces:** none.

- [ ] **Step 1: The number** (the spec's "Open before building", item 3). `git fetch origin`; read the manifests and `CHANGELOG.md` on `origin/main`. Use the next minor version: `0.12.0` if `main` is at 0.11.1.

- [ ] **Step 2: Version and changelog.** Set the four version fields and the version string in `tests/test_promotion_path_contract.py`. Add a changelog section for the version, headed `## <version> (<date>)` above `## 0.11.1`, dated the day the pull request opens: migration now compares an installed contract with the templates block by block and proposes every block the contract lacks or holds in an older wording; new `references/contract-upgrade.md` and `scripts/contract_upgrade.py`; a feature set is approved whole and written as whole blocks, and a block in local wording is kept unless approved on its own line; the cross-repository set is no longer applied clause by clause; migration's contract-text step needs `python3` 3.10 or later.

- [ ] **Step 3: Static checks.**

```bash
python3 -m unittest discover -s tests
git diff --check origin/main...HEAD
for f in .claude-plugin/plugin.json .claude-plugin/marketplace.json .codex-plugin/plugin.json .agents/plugins/marketplace.json; do python3 -m json.tool "$f" > /dev/null || echo "invalid: $f"; done
python3 scripts/contract_upgrade.py record-wordings
git status --short scripts/known-wordings.txt
```

Expected: tests OK; no output from the next two; `record-wordings` appends nothing, so `git status` prints nothing.

- [ ] **Step 4: Both commands by hand, from a scratch directory.** Copy `tests/fixtures/contracts/0.8.0.md` to `<scratch>/docs/agents/issue-tracker.md`, run `diff` on it, pick three ids, run `apply`, run `diff` again and see those three gone and the rest unchanged.

- [ ] **Step 5: Codex** (the spec's "Open before building", item 1). Repeat Step 4 from a Codex session with the plugin installed, reaching the script as the skill does. If no Codex environment is available, record it as not run; do not claim it.

- [ ] **Step 6: Acceptance scenarios 19 and 41** in a scratch repository, from Claude Code and from Codex. The contract-text step needs no live Linear workspace; the rest of a migration run does. Record which parts ran.

- [ ] **Step 7: A contract that took the cross-repository set under 0.11.0** (the spec's "Open before building", item 2). If your human partner has one and says to use it, run `diff` on a copy and compare with the spec's "Existing repositories"; write nothing there and copy nothing from it into this repository. Otherwise record it as not checked.

- [ ] **Step 8: Write `tests/contract-upgrade-validation.md`** in the form of `tests/cross-repo-validation.md`: the date, the commit, each check above with what ran, in which agent, and what did not run and why. Report the known-wordings count here.

- [ ] **Step 9: Commit and open the pull request** when your human partner asks for it. Body per `.github/pull_request_template.md`; `Fixes #25`; the checks from the validation record.

```bash
git add .claude-plugin/plugin.json .codex-plugin/plugin.json .claude-plugin/marketplace.json CHANGELOG.md tests/test_promotion_path_contract.py tests/contract-upgrade-validation.md
git commit -m "Release the contract upgrade map"
```

---

## Spec coverage

| Spec | Task |
|---|---|
| Decisions 1, 5, 9, 11, 12 (the default rule) | 6 (reference), 8 (differ) |
| Decisions 2, 13, 14, 18 to 20, 23 (the map's rows) | 6 |
| Decisions 3, 36, 38 (scope, template-origin, hand-rolled Spine) | 6, 8, 11 |
| Decision 4 (no stamp) | nothing is written; no task |
| Decisions 6 to 8, 37 (units, pairing, normalising, one label) | 5, 8, 9 |
| Decision 10 (known wordings) | 7 |
| Decisions 15 to 17, 31 to 35 (sets) | 6, 10, 11 |
| Decisions 21, 22, 24 (the script and when it runs) | 5 to 9, 11 |
| Decisions 25, 27 (documents, acceptance list) | 6, 11, 12 |
| Decision 26 (the lifecycle label) | 3 |
| Decisions 28, 29 (rollout, the shipped clause approval) | 4, 11, 12, 13 |
| Decision 30 (tests replaced) | 11 |
| Rollout, narrow change items 1 to 3 | 1, 2, 3 |
| Error handling | 8 (exit 2), 9 (exit 3, stale ids), 11 (missing interpreter) |
| Testing, checks 1 to 6 and the further tests | 6 (1 to 3), 9 (4 to 6), 5, 7, 8, 10, 11 |
| Open before building, items 1 to 3 | 13 |
