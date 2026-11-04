"""Phrase-level checks that the tracker contract template carries the promotion path.

These catch a dropped section, a rule left keyed to the old "closed" moment, or a
default section the status Action cannot parse. They do not read the instructions
for meaning or exercise Linear.
"""

import pathlib
import re
import sys
import unittest


ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "templates"))

import status_action as sa  # noqa: E402

TEMPLATE = ROOT / "templates/issue-tracker.linear.md"
PATH_HEADING = "## Promotion path"
SCOPE_HEADING = "## Completion scope and release stages"


def section(text, heading):
    """Body of a level-2 section, ignoring headings inside fenced code."""
    start = text.index(heading)
    out, fenced = [], False
    for line in text[start + len(heading):].splitlines(keepends=True):
        if line.lstrip().startswith(("```", "~~~")):
            fenced = not fenced
        elif not fenced and line.startswith("## "):
            break
        out.append(line)
    return "".join(out)


def bullet(text, fragment):
    """The one line of `text` that contains `fragment`."""
    lines = [line for line in text.splitlines() if fragment in line]
    assert len(lines) == 1, (fragment, len(lines))
    return lines[0]


def rendered(text):
    for key, value in {"TEAM_KEY": "ENG", "TEAM_ID": "team-1", "PROJECT_NAME": "Proj",
                       "PROJECT_ID": "proj-1", "GITHUB_INTEGRATION": "true",
                       "RELEASE_TRACKING": "off", "DEFAULT_BRANCH": "main"}.items():
        text = text.replace("{{%s}}" % key, value)
    return text


class TemplateTest(unittest.TestCase):
    def setUp(self):
        self.text = TEMPLATE.read_text()
        self.path = section(self.text, PATH_HEADING)

    def test_section_precedes_completion_scope(self):
        self.assertLess(self.text.index(PATH_HEADING), self.text.index(SCOPE_HEADING))

    def test_default_section_is_the_one_row_path(self):
        unfenced = re.sub(r"```.*?```", "", self.path, flags=re.S)
        rows = [l for l in unfenced.splitlines() if l.startswith("|")]
        self.assertEqual(len(rows), 3, "header, separator, one row")
        self.assertEqual([c.strip() for c in rows[2].strip("|").split("|")][0::2],
                         ["`{{DEFAULT_BRANCH}}`", "`Done`"])
        for line in ["- Status driver: `linear`",
                     "- Also merged on this team: `none`",
                     "- Role statuses: Todo `Todo`, In Progress `In Progress`, "
                     "In Review `In Review`, Needs Human `Needs Human`",
                     "- Secret store: `repository`"]:
            self.assertIn(line + "\n", self.path)
        self.assertNotIn("Release record", "\n".join(l for l in unfenced.splitlines() if l.startswith("- Release")))

    def test_release_row_is_bare_wherever_shown(self):
        self.assertIn("| release |", self.text)
        self.assertNotIn("| `release` |", self.text)

    def test_rendered_template_parses_to_one_row(self):
        c = sa.parse_contract(rendered(self.text), "main")
        self.assertEqual(c.steps, (sa.Step("main", "Done"),))
        self.assertEqual((c.driver, c.release, c.entry_branch, c.secret_store), ("linear", None, "main", "repository"))
        self.assertEqual(c.also_merged, frozenset())

    def test_status_flow(self):
        flow = bullet(self.text, "**Status flow:**")
        self.assertIn("never set a status ahead of its evidence", flow)
        self.assertIn("set the entry step's status", flow)

    def test_closing_the_parent(self):
        body = bullet(self.text, "**Closing the parent:**")
        self.assertIn("last unmerged sub-issue", body)
        self.assertNotIn("last open sub-issue", body)

    def test_ready_for_dev_evidence_and_feature_pattern(self):
        self.assertIn("has merged (reached the entry step) or was canceled", self.text)
        self.assertIn("has not merged", section(self.text, SCOPE_HEADING))

    def test_retirement_trigger(self):
        body = section(self.text, "## Retiring specs and plans")
        self.assertIn("has merged", body)

    def test_branches_bullet_counts_as_merged(self):
        self.assertIn("counts as merged", bullet(self.text, "**Branches carry the identifier:**"))

    def test_promotion_prs_and_commit_messages(self):
        flow = section(self.text, "## Working conventions (every session)")
        self.assertIn("carry no magic words", flow)
        self.assertRegex(flow, r"never in commit messages")

    def test_entry_branch_in_landing_and_links(self):
        landing = bullet(self.text, "**Commit the spec file alone**")
        self.assertIn("entry branch", landing)
        self.assertIn("entry branch", bullet(self.text, "**Repo links outlive branches:**"))

    def test_default_merge_to_done_rule_is_conditional(self):
        scope = section(self.text, SCOPE_HEADING)
        self.assertRegex(scope, r"one-row path, the default merge-to-Done rule stays")

    def test_no_em_dash_outside_the_existing_literal(self):
        base = re.sub(r"UNVERIFIED — manual verification required", "", self.text)
        self.assertNotIn("—", base)


if __name__ == "__main__":
    unittest.main()
