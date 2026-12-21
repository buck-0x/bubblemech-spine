"""Contract parsing for the status Action (templates/status_action.py)."""

import dataclasses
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
READY_FOR_DEV_ROW = "| Ready for Dev | implementation complete, nothing deployed | `none` |"

TABLE_HEAD = "| Step | Reached when | This team's status |\n|---|---|---|\n"
STAGING_ROW = "| `staging` | the change has reached `staging` | `In Staging` |\n"
MAIN_ROW = "| `main` | the change has reached `main` | `In Main` |\n"
RELEASE_ROW = "| release | a release record contains the change | `Done` |\n"
TAGS_RECORD = "- Release record: `tags matching v* except *-* via Release`\n"
ROLES_LINE = ("- Role statuses: Todo `Todo`, In Progress `In Progress`, "
              "In Review `In Review`, Needs Human `Blocked`\n")

THREE_ROWS_NO_DRIVER = TABLE_HEAD + STAGING_ROW + MAIN_ROW + RELEASE_ROW + "\n" + TAGS_RECORD
THREE_ROWS = THREE_ROWS_NO_DRIVER + "- Status driver: `action`\n"
THREE_ROWS_WITH_ROLES = THREE_ROWS + "- Also merged on this team: `In QA`\n" + ROLES_LINE
RELEASE_FIRST = TABLE_HEAD + RELEASE_ROW + STAGING_ROW + "\n" + TAGS_RECORD
TWO_RELEASE_ROWS = TABLE_HEAD + STAGING_ROW + RELEASE_ROW + RELEASE_ROW + "\n" + TAGS_RECORD
RELEASE_WITHOUT_RECORD = TABLE_HEAD + STAGING_ROW + RELEASE_ROW
NO_BRANCH_ROW = TABLE_HEAD + RELEASE_ROW + "\n" + TAGS_RECORD
SINGLE_ROW = TABLE_HEAD + "| `main` | the change has reached `main` | `Done` |\n"
SCOPE_LABEL_LEAD = "- Scope label: `scope:release` (override: `none`;"
VALUES = {"TEAM_KEY": "ENG", "TEAM_ID": "team-1", "PROJECT_NAME": "Proj", "PROJECT_ID": "proj-1",
          "PROJECT_SHARED": "no", "GITHUB_INTEGRATION": "true", "API_KEY_VARIABLE": "LINEAR_API_KEY"}


def contract_text(path, release_tracking=False, default_branch="main"):
    """The template rendered for tests, with its promotion path section set to `path`.

    `path` is the body of `## Promotion path`, or None to leave the section out.
    `default_branch` fills the template's own section placeholder.
    """
    text = TEMPLATE.read_text()
    for key, value in {
        **VALUES,
        "DEFAULT_BRANCH": default_branch,
        "RELEASE_TRACKING": "on" if release_tracking else "off",
    }.items():
        text = text.replace("{{%s}}" % key, value)
    if release_tracking:
        assert READY_FOR_DEV_ROW in text, "template stage row changed"
        text = text.replace(READY_FOR_DEV_ROW, READY_FOR_DEV_ROW.replace("`none`", "`Ready for Dev`"))
    text = re.sub(r"^%s\n.*?(?=^## )" % re.escape(PATH_HEADING), "", text, flags=re.M | re.S)
    if path is not None:
        text = text.replace(SCOPE_HEADING, "%s\n\n%s\n%s" % (PATH_HEADING, path, SCOPE_HEADING), 1)
    return text


def parse(path, default_branch="main", **kwargs):
    return sa.parse_contract(contract_text(path, default_branch=default_branch, **kwargs), default_branch)


class ParseContractTest(unittest.TestCase):
    def test_absent_section_is_one_row_default(self):
        c = sa.parse_contract(contract_text(path=None), "trunk")
        self.assertEqual(c.steps, (sa.Step("trunk", "Done"),))
        self.assertEqual((c.driver, c.release, c.entry_branch), ("linear", None, "trunk"))

    def test_contract_without_completion_scope_section_has_release_tracking_off(self):
        text = contract_text(path=None)
        text = re.sub(r"^%s\n.*?(?=^## )" % re.escape(SCOPE_HEADING), "", text, flags=re.M | re.S)
        self.assertNotIn(SCOPE_HEADING, text)
        c = sa.parse_contract(text, "main")
        self.assertEqual((c.steps, c.stages, c.scope_label), ((sa.Step("main", "Done"),), {}, ""))

    def test_scope_label_override_wins_unless_none(self):
        text = contract_text(path=None, release_tracking=True)
        self.assertIn(SCOPE_LABEL_LEAD, text, "template scope label line changed")
        lead = "- Scope label: `scope:release` "
        cases = {
            lead + "(override: `release-scope`;": "release-scope",
            lead + "(Override: `release-scope`;": "release-scope",
            lead + "(override: `release-scope` (the team's label);": "release-scope",
            lead + "(override: `release-scope`, the team's label;": "release-scope",
            lead + "(override `release (prod)`;": "release (prod)",
            lead + "(override: ` release-scope `;": "release-scope",
            lead + "(override: `None`;": "scope:release",
            lead + "(override: none;": "scope:release",
            lead + "(overrides: `release-scope`;": "release-scope",
            lead + "(overrides: `none`;": "scope:release",
            "- Scope label: `release-scope` (this overrides `scope:release`;": "release-scope",
            "- Scope label: `release-scope` (override: `none`;": "release-scope",
            "- Scope label: `release-scope` (no override is set;": "release-scope",
            "- Scope label: `release-override` (override: `none`;": "release-override",
            "- Scope label: `scope:override` (override: `deploy`;": "deploy",
        }
        for line, label in cases.items():
            with self.subTest(line):
                c = sa.parse_contract(text.replace(SCOPE_LABEL_LEAD, line), "main")
                self.assertEqual(c.scope_label, label)

    def test_scope_label_override_without_a_readable_value_is_rejected(self):
        text = contract_text(path=None, release_tracking=True)
        lead = "- Scope label: `scope:release` "
        for tail in ("(override: Release Scope;", "(overrides: Release Scope;", "(override: ;", "(override: ``;", "(override:\n  `release-scope`;"):
            with self.subTest(tail), self.assertRaisesRegex(sa.ContractError, "override"):
                sa.parse_contract(text.replace(SCOPE_LABEL_LEAD, lead + tail), "main")

    def test_scope_label_line_is_needed_only_when_release_tracking_is_on(self):
        off = contract_text(path=None).replace("- Scope label:", "- Label:")
        self.assertEqual(sa.parse_contract(off, "main").scope_label, "")
        on = contract_text(path=None, release_tracking=True).replace("- Scope label:", "- Label:")
        with self.assertRaisesRegex(sa.ContractError, "Scope label"):
            sa.parse_contract(on, "main")

    def test_simple_example_parses(self):
        c = sa.parse_contract((ROOT / "docs/examples/issue-tracker.simple.md").read_text(), "main")
        self.assertEqual((c.steps, c.stages, c.scope_label), ((sa.Step("main", "Done"),), {}, ""))

    def test_fully_rendered_template_parses(self):
        for tracking, label in (("off", ""), ("on", "scope:release")):
            text = TEMPLATE.read_text()
            for key, value in {**VALUES, "DEFAULT_BRANCH": "main", "RELEASE_TRACKING": tracking,
                               "EXTRA_PROJECTS": "none", "TEAM_PROPERTY": "none", "PROJECT_PROPERTY": "none"}.items():
                text = text.replace("{{%s}}" % key, value)
            with self.subTest(tracking):
                self.assertNotIn("{{", text)
                c = sa.parse_contract(text, "main")
                self.assertEqual((c.scope_label, c.steps), (label, (sa.Step("main", "Done"),)))

    def test_release_tracking_off_makes_no_issue_release_scope(self):
        off = sa.parse_contract(contract_text(path=None, release_tracking=False), "main")
        on = sa.parse_contract(contract_text(path=None, release_tracking=True), "main")
        self.assertEqual((off.scope_label, off.stages), ("", {}))
        self.assertNotIn(off.scope_label, frozenset({"scope:release", "bug"}))
        self.assertEqual(on.scope_label, "scope:release")

    def test_three_row_path(self):
        c = sa.parse_contract(contract_text(path=THREE_ROWS), "main")
        self.assertEqual([s.status for s in c.steps], ["In Staging", "In Main", "Done"])
        self.assertEqual(c.release, sa.ReleaseRecord("tags", "v*", "*-*", "Release"))
        self.assertEqual((c.entry_branch, c.driver), ("staging", "action"))

    def test_driver_defaults_by_row_count(self):
        self.assertEqual(sa.parse_contract(contract_text(path=THREE_ROWS_NO_DRIVER), "main").driver, "action")

    def test_release_record_kinds(self):
        self.assertEqual(sa.parse_release_record("tags matching v* except *-* via Release"),
                         sa.ReleaseRecord("tags", "v*", "*-*", "Release"))
        self.assertEqual(sa.parse_release_record("GitHub Releases"), sa.ReleaseRecord("github-releases"))
        self.assertEqual(sa.parse_release_record("deploy workflow Deploy to production"),
                         sa.ReleaseRecord("deploy", workflow="Deploy", environment="production"))
        self.assertEqual(sa.parse_release_record("deploy workflow Ship to prod to production"),
                         sa.ReleaseRecord("deploy", workflow="Ship to prod", environment="production"))

    def test_rejects_invalid_paths(self):
        for rows in (RELEASE_FIRST, TWO_RELEASE_ROWS, RELEASE_WITHOUT_RECORD, NO_BRANCH_ROW):
            with self.assertRaises(sa.ContractError):
                sa.parse_contract(contract_text(path=rows), "main")

    def test_roles_also_merged_stages_scope(self):
        c = sa.parse_contract(contract_text(path=THREE_ROWS_WITH_ROLES, release_tracking=True), "main")
        self.assertEqual(c.roles["needs_human"], "Blocked")
        self.assertEqual(c.also_merged, frozenset({"In QA"}))
        self.assertEqual(c.stages, {"Ready for Dev": "Ready for Dev"})
        self.assertIn("Ready for Dev", c.stage_statuses)
        self.assertEqual(c.scope_label, "scope:release")

    def test_where_issues_live(self):
        c = sa.parse_contract(contract_text(path=None), "main")
        self.assertEqual((c.team_key, c.team_id, c.integration), ("ENG", "team-1", True))


class ContractDetailTest(unittest.TestCase):
    def test_defaults_when_lines_are_absent(self):
        c = parse(THREE_ROWS_NO_DRIVER)
        self.assertEqual(c.also_merged, frozenset())
        self.assertEqual(c.roles, {"todo": "Todo", "in_progress": "In Progress",
                                   "in_review": "In Review", "needs_human": "Needs Human"})
        self.assertEqual(c.secret_store, "repository")
        self.assertEqual(c.project_id, "proj-1")

    def test_role_override_leaves_other_roles_canonical(self):
        c = parse(THREE_ROWS_WITH_ROLES)
        self.assertEqual((c.roles["todo"], c.roles["in_review"]), ("Todo", "In Review"))

    def test_also_merged_lists_several_statuses(self):
        c = parse(THREE_ROWS + "- Also merged on this team: `In QA`, `In UAT`\n")
        self.assertEqual(c.also_merged, frozenset({"In QA", "In UAT"}))
        self.assertEqual(parse(THREE_ROWS + "- Also merged on this team: `none`\n").also_merged, frozenset())

    def test_secret_store_forms(self):
        for value in ("repository", "organization", "environment production"):
            with self.subTest(value=value):
                self.assertEqual(parse(THREE_ROWS + "- Secret store: `%s`\n" % value).secret_store, value)

    def test_one_row_driver_can_be_action(self):
        self.assertEqual(parse(SINGLE_ROW + "\n- Status driver: `action`\n").driver, "action")

    def test_single_row_path_reads_the_table(self):
        c = parse(SINGLE_ROW + "\n- Status driver: `linear`\n", default_branch="trunk")
        self.assertEqual((c.steps, c.driver, c.is_multi_row), ((sa.Step("main", "Done"),), "linear", False))

    def test_path_properties(self):
        c = parse(THREE_ROWS)
        self.assertEqual(c.branch_steps, (sa.Step("staging", "In Staging"), sa.Step("main", "In Main")))
        self.assertEqual((c.entry_branch, c.last_status, c.is_multi_row), ("staging", "Done", True))
        self.assertEqual((c.stages, c.stage_statuses), ({}, frozenset()))
        self.assertTrue(c.steps[-1].is_release)
        self.assertFalse(c.steps[0].is_release)

    def test_backticked_release_names_a_branch(self):
        rows = TABLE_HEAD + "| `release` | the change has reached `release` | `In Release` |\n" + \
            "| `main` | the change has reached `main` | `Done` |\n"
        c = parse(rows)
        self.assertEqual([s.branch for s in c.steps], ["release", "main"])
        self.assertIsNone(c.release)

    def test_release_record_without_release_row_is_ignored(self):
        self.assertIsNone(parse(SINGLE_ROW + "\n" + TAGS_RECORD).release)

    def test_stage_table_omits_done_and_unmapped_rows(self):
        c = parse(None, release_tracking=True)
        self.assertEqual(c.stages, {"Ready for Dev": "Ready for Dev"})

    def test_fenced_headings_are_not_sections(self):
        decoy_row = "| `decoy` | the change has reached `decoy` | `Done` |\n"
        decoy = "```markdown\n%s\n\n%s%s```\n\n" % (PATH_HEADING, TABLE_HEAD, decoy_row)
        text = contract_text(THREE_ROWS).replace("## Where issues live", decoy + "## Where issues live", 1)
        self.assertEqual(sa.parse_contract(text, "main").entry_branch, "staging")

    def test_release_record_errors(self):
        for text in ("", "whenever", "tags matching", "tags matching v* via", "deploy workflow Deploy",
                     "deploy workflow  to production", "GitHub Releases via"):
            with self.subTest(text=text), self.assertRaises(sa.ContractError):
                sa.parse_release_record(text)

    def test_malformed_lines_and_rows_are_rejected(self):
        cases = {
            "unknown driver": THREE_ROWS_NO_DRIVER + "- Status driver: `manual`\n",
            "unknown secret store": THREE_ROWS + "- Secret store: `vault`\n",
            "bad release record": THREE_ROWS_NO_DRIVER.replace(TAGS_RECORD, "- Release record: `whenever`\n"),
            "unknown role": THREE_ROWS + "- Role statuses: Blocked `Blocked`\n",
            "short row": TABLE_HEAD + "| `staging` | the change has reached `staging` |\n",
            "blank status": TABLE_HEAD + "| `staging` | the change has reached `staging` | |\n",
            "no rows": TABLE_HEAD,
        }
        for name, path in cases.items():
            with self.subTest(name), self.assertRaises(sa.ContractError):
                parse(path)

    def test_error_names_the_broken_rule(self):
        with self.assertRaisesRegex(sa.ContractError, "release row must come last"):
            parse(TWO_RELEASE_ROWS.replace(RELEASE_ROW + RELEASE_ROW, RELEASE_ROW + MAIN_ROW))
        with self.assertRaisesRegex(sa.ContractError, "Release record"):
            parse(RELEASE_WITHOUT_RECORD)

    def test_missing_contract_pieces_are_rejected(self):
        text = contract_text(None)
        broken = {
            "no team": text.replace("- Team:", "- Squad:"),
            "no project id": re.sub(r"\(id `proj-1`\)", "", text),
            "bad integration": text.replace("installed: `true`", "installed: `maybe`"),
            "no Done row": re.sub(r"^\| Done \|.*\n", "", text, flags=re.M),
        }
        for name, bad in broken.items():
            with self.subTest(name), self.assertRaises(sa.ContractError):
                sa.parse_contract(bad, "main")


class SharedLineTest(unittest.TestCase):
    LINE = "- Shared with other repositories:"

    def shared(self, line):
        kept = [l for l in contract_text(None).splitlines() if not l.startswith(self.LINE)]
        if line is not None:
            kept.insert(next(i for i, l in enumerate(kept) if l.startswith("- Project:")) + 1, line)
        return sa.parse_contract("\n".join(kept) + "\n", "main").project_shared

    def test_yes_in_any_case_with_or_without_backticks_is_shared(self):
        for value in ("`yes`", "yes", "`YES`", "Yes"):
            self.assertTrue(self.shared(f"{self.LINE} {value}"), value)

    def test_anything_else_is_not_shared(self):
        for line in (None, f"{self.LINE} `no`", f"{self.LINE} `{{{{PROJECT_SHARED}}}}`",
                     f"{self.LINE} `sometimes`", self.LINE):
            self.assertFalse(self.shared(line), line)

    def test_field_is_last_and_defaults_to_false(self):
        field = dataclasses.fields(sa.Contract)[-1]
        self.assertEqual((field.name, field.default), ("project_shared", False))


if __name__ == "__main__":
    unittest.main()
