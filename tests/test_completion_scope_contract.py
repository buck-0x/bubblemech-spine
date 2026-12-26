"""Phrase-level consistency checks for the completion-scope surfaces.

These catch a renamed section, a dropped rule, an unrendered placeholder,
or an example mapping a stage to a completed category. They do not read
the instructions for meaning, exercise Linear, or run an agent.
"""

import json
import pathlib
import re
import unittest


ROOT = pathlib.Path(__file__).resolve().parents[1]
TEMPLATE = ROOT / "templates/issue-tracker.linear.md"
SECTION = "## Completion scope and release stages"
STAGES = ["Ready for Dev", "Dev Acceptance", "Ready for Production", "Production Acceptance", "Done"]
NON_COMPLETED = {"unstarted", "started"}


def read(path):
    return (ROOT / path).read_text()


def section(text, heading):
    """Body of a level-2 section, ignoring headings inside fenced code."""
    start = text.index(heading)
    lines = text[start + len(heading):].splitlines(keepends=True)
    out, fenced = [], False
    for line in lines:
        if line.lstrip().startswith(("```", "~~~")):
            fenced = not fenced
        elif not fenced and line.startswith("## "):
            break
        out.append(line)
    return "".join(out)


def stage_rows(text):
    rows = {}
    for line in text.splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) == 3 and cells[0] in STAGES:
            rows[cells[0]] = cells[2]
    return rows


class TemplateTest(unittest.TestCase):
    def setUp(self):
        self.text = TEMPLATE.read_text()

    def test_placeholders(self):
        found = set(re.findall(r"\{\{([A-Z_]+)\}\}", self.text))
        self.assertLessEqual({"TEAM_KEY", "TEAM_ID", "PROJECT_NAME", "PROJECT_ID", "PROJECT_SHARED",
                              "GITHUB_INTEGRATION", "RELEASE_TRACKING", "DEFAULT_BRANCH"}, found)
        setup = read("skills/setup-linear-tracking/SKILL.md")
        step6 = setup[setup.index("### 6. Write the config files"):setup.index("### 7.")]
        migrate = read("skills/migrate-linear-tracking/SKILL.md")
        coordination = set(re.findall(r"\{\{([A-Z_]+)\}\}", read("templates/coordination-section.linear.md")))
        # setup step 6 also renders the Coordination section
        for name, text, expected in [("setup step 6", step6, found | coordination), ("migrate skill", migrate, found)]:
            named = set(re.findall(r"\{\{([A-Z_]+)\}\}", text))
            self.assertEqual(named, expected, f"{name} must name every template placeholder")

    def test_section_precedes_pr_review(self):
        self.assertLess(self.text.index(SECTION), self.text.index("## PR review"))

    def test_stage_table_defaults_unmapped(self):
        rows = stage_rows(section(self.text, SECTION))
        self.assertEqual(list(rows), STAGES)
        for stage in STAGES[:-1]:
            self.assertEqual(rows[stage], "`none`", stage)
        self.assertEqual(rows["Done"], "`Done`")

    def test_release_rules_present(self):
        body = section(self.text, SECTION)
        for phrase in ["Related to <ID>", "scope:release", "## Release evidence",
                       "parent auto-close off", "never infer", "Release target".lower()]:
            self.assertIn(phrase.lower(), body.lower(), phrase)

    def test_retirement_names_release_obligations(self):
        body = section(self.text, "## Retiring specs and plans")
        self.assertIn("Release obligations outstanding at retirement", body)
        self.assertIn("Release evidence incomplete at retirement", body)

    def test_markers_intact(self):
        self.assertIn("<!-- WAYFINDING-SECTION", self.text)
        self.assertIn("<!-- SPINE-SECTION", self.text)
        self.assertIn("## If this file is not enough", self.text)


class ExampleTest(unittest.TestCase):
    def check_example(self, path, expected_tracking):
        text = read(path)
        self.assertNotIn("{{", text, "unrendered placeholder")
        self.assertIn(SECTION, text)
        body = section(text, SECTION)
        self.assertIn(f"Release tracking: `{expected_tracking}`", body)
        rows = stage_rows(body)
        self.assertEqual(list(rows), STAGES)
        return rows

    def test_simple_example_off(self):
        rows = self.check_example("docs/examples/issue-tracker.simple.md", "off")
        for stage in STAGES[:-1]:
            self.assertEqual(rows[stage], "`none`")

    def test_powertrain_example_categories(self):
        rows = self.check_example("docs/examples/issue-tracker.powertrain.md", "on")
        for stage in STAGES[:-1]:
            match = re.search(r"\((\w+),", rows[stage])
            self.assertIsNotNone(match, f"{stage} row must state its category")
            self.assertIn(match.group(1), NON_COMPLETED, stage)
        self.assertIn("(completed", rows["Done"])

    def test_powertrain_migration_plan_is_read_only(self):
        text = read("docs/examples/powertrain-release-migration.md")
        for phrase in ["Nothing here has been applied", "No status is renamed",
                       "no Done issue is reopened", "Related to"]:
            self.assertIn(phrase, text)


class CrossSurfaceTest(unittest.TestCase):
    def test_fundamentals_invariant(self):
        text = read("references/fundamentals.md")
        self.assertIn("## Completion scope", text)
        self.assertIn("ten invariants", text)
        self.assertIn("Related to <ID>", text)

    def test_lifecycle_boundary(self):
        text = read("skills/linear-tracking/SKILL.md")
        self.assertIn("| Advance a release stage |", text)
        self.assertIn("Related to <ID>", text)
        self.assertIn("never relabel", text)

    def test_orientation_reports_obligations(self):
        text = read("skills/orient-spine/SKILL.md")
        self.assertIn("## Release obligations", text)
        for warning in ["release stage mismatch", "release owner missing", "release label missing from team"]:
            self.assertIn(warning, text)

    def test_setup_and_migration_opt_in(self):
        setup = read("skills/setup-linear-tracking/SKILL.md")
        self.assertIn("### 5a. Offer release tracking", setup)
        self.assertIn("{{RELEASE_TRACKING}}", setup)
        upgrade = read("references/contract-upgrade.md")
        self.assertIn("SYNC-TODO: completion scope section not installed", upgrade)
        migrate = read("skills/migrate-linear-tracking/SKILL.md")
        self.assertIn("**Completion scope, every lane.**", migrate)

    def test_validation_rows(self):
        text = read("references/settings-validation.md")
        for row in ["| Release tracking / local |", "| Scope label / team and workspace |",
                    "| Stage states / team |", "| Git automation into stages / team and target branch |",
                    "| Release automations / team |"]:
            self.assertIn(row, text)

    def test_readme_and_manifests(self):
        testing = read("tests/README.md")  # the acceptance list moved here from README.md
        self.assertIn("tests/completion-scope-scenarios.md", testing)
        claude = json.loads(read(".claude-plugin/plugin.json"))
        skills = sorted(p.name for p in (ROOT / "skills").iterdir() if (p / "SKILL.md").exists())
        self.assertEqual(skills, sorted(s.split("/")[-1] for s in claude["skills"]))


if __name__ == "__main__":
    unittest.main()
