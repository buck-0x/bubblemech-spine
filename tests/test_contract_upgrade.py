"""Checks for the contract upgrade route.

The files under tests/fixtures/contracts/ are tracker contracts rendered from
templates/issue-tracker.linear.md at released revisions (RENDERED) with VALUES. They are
checked in because a CI checkout may be shallow. Never reformat them: the tests compare
them block by block.
"""

import collections, inspect, json   # beside the existing imports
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


class FixtureTest(unittest.TestCase):
    def test_the_rendered_contracts_are_checked_in(self):
        self.assertEqual(sorted(p.stem for p in FIXTURE_DIR.glob("*.md")), sorted(RENDERED))
        for version in RENDERED:
            self.assertNotIn("{{", fixture(version), version)

    def test_each_parses_to_a_one_row_path(self):
        for version in RENDERED:
            text = fixture(version)
            contract = sa.parse_contract(text, "trunk")
            self.assertEqual(len(contract.steps), 1, version)
            self.assertEqual(contract.entry_branch, "main" if "## Promotion path" in text else "trunk", version)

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
                             ["-c", "user.email=t@example.com", "-c", "user.name=T",
                              "-c", "commit.gpgsign=false", "commit", "-qm", "fixture"]):
                    subprocess.check_call(["git", *args], cwd=repo)
                os.chdir(repo)
                # A contract with the section names its first row; one without falls back to the default.
                expected = "main" if "## Promotion path" in fixture(version) else "trunk"
                self.assertEqual(validator.entry_branch("HEAD", "trunk"), expected, version)
                os.chdir(ROOT)


class LifecycleSkillTest(unittest.TestCase):
    def test_the_to_spec_guard_names_no_version(self):
        skill = (ROOT / "skills/linear-tracking/SKILL.md").read_text()
        self.assertNotIn("0.6.0 and earlier", skill)
        self.assertIn("a contract without it defines no to-spec parents", skill)
        self.assertIn("Whatever the contract's version", skill)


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

    def test_an_indented_fence_opens_no_section_and_no_block(self):
        cases = {"## A\n\nPara text.\n\n  ```\n## Inside\n- x\n  ```\n": ["Para text.\n", "  ```\n## Inside\n- x\n  ```\n"],
                 "## A\n\nPara text\n  ```\n  a\n\n## Inside\n  ```\n": ["Para text\n  ```\n  a\n\n## Inside\n  ```\n"]}
        for text, blocks in cases.items():
            sections = cu.parse(text)
            self.assertEqual("".join(s.raw for s in sections), text)
            self.assertEqual([s.name for s in sections], ["(intro)", "A"])
            self.assertEqual([(b.kind, b.text) for _, b in cu.walk(sections)], [("para", t) for t in blocks])

    def test_an_item_travels_with_its_nested_items(self):
        amend = next(b for _, b in cu.walk(sections_of(SPINE)) if b.label == "Amend only at events")
        for lead in ("**Spec approval.**", "**Plan retirement.**", "**Human request.**"):
            self.assertIn(lead, amend.text)

    def test_only_a_list_item_has_a_label(self):
        path = section(sections_of(TEMPLATE), "Promotion path")
        bold = next(b for b in path.items if isinstance(b, cu.Block) and b.text.startswith("**Status driver** is"))
        self.assertEqual((bold.kind, bold.label), ("para", None))
        self.assertEqual(cu.name_of(bold), '"**Status driver** is `linear` (the team\'s"')
        retiring = section(sections_of(TEMPLATE), "Retiring specs and plans")
        delete = next(b for b in retiring.items if isinstance(b, cu.Block) and b.text.startswith("5. Delete"))
        self.assertEqual(cu.name_of(delete), '"Delete the spec file and the"')
        bullet = cu.parse("## S\n\n- an unlabelled bullet with seven words here\n")[1].items[0]
        self.assertEqual(cu.name_of(bullet), '"an unlabelled bullet with seven words"')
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


if __name__ == "__main__":
    unittest.main()
