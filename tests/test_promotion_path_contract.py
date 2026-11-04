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
        self.assertNotIn("\n- Release record:", unfenced)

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
        self.assertIn("The rule for every route: never set a status ahead of its evidence.", flow)
        self.assertIn("`Status repaired to <status>: <cause>`", flow)
        self.assertNotIn("do not set those two by hand", flow)
        self.assertNotIn("happen automatically via PR magic words", flow)

    def test_closing_the_parent(self):
        body = bullet(self.text, "**Closing the parent:**")
        self.assertIn("last unmerged sub-issue", body)
        self.assertNotIn("last open sub-issue", body)

    def test_ready_for_dev_evidence_and_feature_pattern(self):
        self.assertIn("has merged (reached the entry step) or was canceled", self.text)
        self.assertIn("has not merged", section(self.text, SCOPE_HEADING))

    def test_retirement_trigger(self):
        body = section(self.text, "## Retiring specs and plans")
        self.assertIn("a to-spec parent has merged (reached the entry step) and each implementation-scope child "
                      "has merged or been canceled, retire its documents", body)
        self.assertIn("the trigger is merged, not Done", body)
        self.assertIn("for a release-scope parent the trigger stays Done", body)
        self.assertNotIn("reaching Done", body)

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

    def test_explanations_never_shadow_a_parsed_line(self):
        labels = ["Status driver", "Also merged on this team", "Role statuses", "Secret store", "Release record"]
        unfenced = re.sub(r"```.*?```", "", self.path, flags=re.S)
        for label in labels:
            self.assertEqual(len(re.findall(r"(?m)^\s*[-*]\s+%s\s*:" % label, unfenced)),
                             0 if label == "Release record" else 1, label)

    def test_each_optional_line_can_be_omitted(self):
        text = rendered(self.text)
        defaults = {"Status driver": ("driver", "linear"), "Secret store": ("secret_store", "repository"),
                    "Also merged on this team": ("also_merged", frozenset()),
                    "Role statuses": ("roles", sa.parse_contract(text, "main").roles)}
        for label, (attr, expected) in defaults.items():
            line = re.search(r"(?m)^- %s:.*\n" % label, text)[0]
            c = sa.parse_contract(text.replace(line, "", 1), "main")
            self.assertEqual(getattr(c, attr), expected, label)
            self.assertEqual(c.steps, (sa.Step("main", "Done"),), label)

    def test_multi_row_example_parses_when_copied(self):
        fenced = re.search(r"```markdown\n(.*?)```", self.path, re.S)[1]
        text = rendered(self.text)
        a = text.index(PATH_HEADING)
        b = text.index(SCOPE_HEADING)
        c = sa.parse_contract(text[:a] + PATH_HEADING + "\n\n" + fenced + "\n" + text[b:], "main")
        self.assertEqual([s.status for s in c.steps], ["In Staging", "In Main", "Done"])
        self.assertEqual((c.entry_branch, c.driver, c.secret_store), ("staging", "action", "repository"))
        self.assertIsNotNone(c.release)
        self.assertEqual(c.also_merged, frozenset())

    def test_multi_row_default_merge_rule_and_path_facts(self):
        self.assertIn("effective merge rule for targets outside the path must be \"no action\"", self.path)
        self.assertIn("Release-scope issues stay off the path", self.path)
        self.assertIn("long-lived and never rewritten", self.path)

    def test_completion_trigger_by_scope(self):
        done = bullet(self.text, "- **Completion:**")
        self.assertIn("for an implementation-scope issue, when it has merged", done)
        self.assertIn("for a release-scope issue, at completion as before", done)

    def test_ready_for_dev_action_scope_and_canceled(self):
        scope = section(self.text, SCOPE_HEADING)
        self.assertIn("has not merged and was not canceled", scope)
        self.assertIn("satisfies the line and is named as dropped", scope)
        self.assertIn("Ready for Dev only, and only when a `## Release evidence` block exists", scope)

    def test_no_em_dash_outside_the_existing_literal(self):
        base = re.sub(r"UNVERIFIED — manual verification required", "", self.text)
        self.assertNotIn("—", base)


if __name__ == "__main__":
    unittest.main()
