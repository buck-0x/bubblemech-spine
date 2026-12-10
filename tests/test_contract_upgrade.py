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


if __name__ == "__main__":
    unittest.main()
