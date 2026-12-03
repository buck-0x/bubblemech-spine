"""Phrase-level consistency checks for the folder-project surfaces.

These catch a renamed section, a dropped rule, a command or report line that
changed, or a folder file template the status Action cannot parse. They do not
read the instructions for meaning, exercise Linear or GitHub, or run an agent.
"""

import pathlib
import re
import sys
import unittest


ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "templates"))

import status_action as sa  # noqa: E402

FOLDER_TEMPLATE = ROOT / "templates/folder-project.md"
TRACKER = ROOT / "templates/issue-tracker.linear.md"
DASHES = (chr(0x2014), chr(0x2013))
# The stale-copy check's second command, for an `A` line: only commits the entry branch has that HEAD lacks.
HISTORY_CHECK = "git log --oneline -1 --full-history HEAD..<remote>/<entry branch> -- <path>"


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


def subsection(text, heading):
    """Body of a level-3 section of a reference, ignoring headings inside fenced code."""
    start = text.index("\n" + heading + "\n") + len(heading) + 1
    out, fenced = [], False
    for line in text[start:].splitlines(keepends=True):
        if line.lstrip().startswith(("```", "~~~")):
            fenced = not fenced
        elif not fenced and line.startswith(("## ", "### ")):
            break
        out.append(line)
    return "".join(out)


class FolderTemplateTest(unittest.TestCase):
    def setUp(self):
        self.text = FOLDER_TEMPLATE.read_text()
        self.reference = read("references/folder-projects.md")

    def test_shape(self):
        self.assertTrue(self.text.startswith(sa.FOLDER_HEADING + "\n"))
        self.assertIn("- Project: `{{FOLDER_PROJECT_NAME}}` (id `{{FOLDER_PROJECT_ID}}`)", self.text)
        self.assertIn("- Shared with other repositories: `{{FOLDER_PROJECT_SHARED}}`", self.text)

    def test_placeholders_are_named_in_the_reference_only(self):
        found = set(re.findall(r"\{\{([A-Z_]+)\}\}", self.text))
        self.assertEqual(found, {"FOLDER_PROJECT_NAME", "FOLDER_PROJECT_ID", "FOLDER_PROJECT_SHARED"})
        self.assertEqual(set(re.findall(r"\{\{(FOLDER_[A-Z_]+)\}\}", self.reference)), found)
        for path in ("skills/setup-linear-tracking/SKILL.md", "skills/migrate-linear-tracking/SKILL.md"):
            self.assertNotIn("{{FOLDER_", read(path), path)

    def test_rendered_file_is_one_the_action_can_use(self):
        text = (self.text.replace("{{FOLDER_PROJECT_NAME}}", "Design System")
                .replace("{{FOLDER_PROJECT_ID}}", "proj-ds").replace("{{FOLDER_PROJECT_SHARED}}", "yes"))
        self.assertEqual(sa.folder_projects({"ui/linear-project.md": text}),
                         ([sa.FolderProject("ui/linear-project.md", "proj-ds", True)], []))

    def test_unrendered_file_is_placeholder_values(self):
        _, lines = sa.folder_projects({"ui/linear-project.md": self.text})
        self.assertEqual(lines, ["folder project ignored: ui/linear-project.md (placeholder values)"])


class FolderReferenceTest(unittest.TestCase):
    def setUp(self):
        self.text = read("references/folder-projects.md")

    def test_headings(self):
        for heading in ("## The folder file", "## Which copy applies", "## The project for a path",
                        "## Invalid files", "## Where a new item is created", "## Shared projects",
                        "## Rendering the file"):
            self.assertIn(heading, self.text)

    def test_commands_and_strings(self):
        for phrase in ("git ls-files ':(glob)**/linear-project.md'",
                       "git -c core.quotePath=false diff --no-renames --name-status <remote>/<entry branch> "
                       "-- ':(glob)**/linear-project.md'",
                       "# Linear project for this folder", "SYNC-TODO: confirm project for <ID>",
                       "Project: <name> (id <id>)", "SYNC-TODO: folder project text not installed"):
            self.assertIn(phrase, self.text)

    def test_stale_copy_check_asks_on_d_and_m_not_a(self):
        body = section(self.text, "## Which copy applies")
        for phrase in ("`D`", "`M`", "`A`", "no question is asked", "one local read with no fetch"):
            self.assertIn(phrase, body)

    def test_an_a_line_the_entry_branch_removed_is_asked_about(self):
        body = section(self.text, "## Which copy applies")
        for phrase in (HISTORY_CHECK, "removed it", "the remote this repository's PRs are opened against"):
            self.assertIn(phrase, body)

    def test_history_check_reads_only_what_the_entry_branch_gained(self):
        # `HEAD..` keeps a removal from before the branch was cut out of the answer.
        body = section(self.text, "## Which copy applies")
        self.assertNotIn("git log --oneline -1 <remote>/<entry branch> -- <path>", self.text)
        for phrase in ("adds back one removed before the branch was cut", "core.quotePath=false"):
            self.assertIn(phrase, body)

    def test_stale_copy_questions_have_an_unattended_answer(self):
        body = section(self.text, "## Which copy applies")
        for phrase in ("**When nobody is there to answer.**", "SYNC-TODO: confirm project for <ID>",
                       "each remote that has the entry branch's ref"):
            self.assertIn(phrase, body)

    def test_unattended_answer_is_only_for_a_line_that_bears_on_the_item(self):
        body = section(self.text, "## Which copy applies")
        for phrase in ("bears on the item", "its folder holds one of the paths the work will change",
                       "it is a `D` line and the parent's project is not one of this work tree's projects",
                       "Any other item is created where the rules give"):
            self.assertIn(phrase, body)
        self.assertNotIn("For a line that asks, create in the home project", body)

    def test_a_path_the_history_check_cannot_read_is_asked_about(self):
        body = section(self.text, "## Which copy applies")
        for phrase in ("still prints inside double quotes", "a history check that fails", "is read as a commit: ask"):
            self.assertIn(phrase, body)

    def test_no_remote_means_no_check(self):
        body = section(self.text, "## Which copy applies")
        self.assertIn("A repository with no remote has no check", body)
        self.assertIn("none of those present does, ask which, once per work tree", body)
        self.assertNotIn("when no remote or more than one fits", body)

    def test_spec_parent_lookup_reads_every_page(self):
        body = section(self.text, "## Where a new item is created")
        self.assertIn("reads every page of results", body)

    def test_creation_rules(self):
        body = section(self.text, "## Where a new item is created")
        for phrase in ("An existing issue keeps its project", "Children follow their parent",
                       "with no question", "one question before the write", "evidence, never authority",
                       "do not count", "passed explicitly"):
            self.assertIn(phrase, body)

    def test_same_team_and_thin_file(self):
        body = section(self.text, "## The folder file")
        for phrase in ("same team", "never has a contract of its own", "`Also works issues from`"):
            self.assertIn(phrase, body)

    def test_heading_is_the_first_non_blank_line(self):
        # The status Action's test (`_opens_with_folder_heading`); sessions and the audit use the same one.
        self.assertIn("first non-blank line", section(self.text, "## The folder file"))

    def test_invalid_files_match_what_the_action_reports(self):
        body = section(self.text, "## Invalid files")
        for phrase in ("nests nothing", "usable or not", "folder project ignored: <path> (<reason>)",
                       "at the repository root", "nested under <path>", "no project line", "placeholder values"):
            self.assertIn(phrase, body)

    def test_shared_projects(self):
        body = section(self.text, "## Shared projects")
        for phrase in ("claimed, no branch here", "/pull/", "path record", "neither followed nor reported",
                       "Ready for Dev", "Project spine (<owner>/<name>): <link>"):
            self.assertIn(phrase, body)
        self.assertNotIn("assigned to the viewer ties", body)

    def test_no_dashes(self):
        for path in ("references/folder-projects.md", "templates/folder-project.md"):
            for dash in DASHES:
                self.assertNotIn(dash, read(path), path)


class ContractTemplateTest(unittest.TestCase):
    def setUp(self):
        self.text = TRACKER.read_text()
        self.where = section(self.text, "## Where issues live")

    def test_opening_paragraph_names_this_repository(self):
        opening = self.text[:self.text.index("## Where issues live")]
        self.assertIn("relative to this repository's root", opening)
        self.assertIn("whatever directory the session started in", opening)

    def test_shared_line_follows_the_project_line(self):
        lines = self.where.splitlines()
        index = next(i for i, l in enumerate(lines) if l.startswith("- Project:"))
        self.assertEqual(lines[index + 1], "- Shared with other repositories: `{{PROJECT_SHARED}}`")

    def test_routing_paragraph(self):
        self.assertIn("unless a folder project receives it or it follows this repository's to-spec parent", self.where)
        lead = "**Which project a new item goes to.**"
        self.assertIn(lead, self.where)
        routing = self.where[self.where.index(lead):]
        for phrase in ("with no question", "linear-project.md", "# Linear project for this folder",
                       "git ls-files ':(glob)**/linear-project.md'",
                       "git -c core.quotePath=false diff --no-renames --name-status <remote>/<entry branch> "
                       "-- ':(glob)**/linear-project.md'",
                       "An existing issue keeps its project", "one question before the write",
                       "SYNC-TODO: confirm project for <ID>", "same team"):
            self.assertIn(phrase, routing)
        self.assertLess(routing.index("with no question"), routing.index("linear-project.md"))

    def test_stale_copy_check_tells_an_added_file_from_a_removed_one(self):
        lead = "- **Stale-copy check:**"
        bullet = self.where[self.where.index(lead):].split("\n\n")[0]
        for phrase in (HISTORY_CHECK, "the entry branch has since removed it",
                       "the remote this repository's PRs are opened against"):
            self.assertIn(phrase, bullet)

    def test_stale_copy_check_names_the_remote_as_the_reference_does(self):
        bullet = self.where[self.where.index("- **Stale-copy check:**"):].split("\n\n")[0]
        for phrase in ("by its URL", "the upstream one in a clone of a fork", "With no remote, skip the check",
                       "none of those present does, ask which, once per work tree"):
            self.assertIn(phrase, bullet)
        self.assertNotIn("when no remote or more than one fits", bullet)

    def test_stale_copy_check_has_an_unattended_answer(self):
        bullet = self.where[self.where.index("- **Stale-copy check:**"):].split("\n\n")[0]
        for phrase in ("With nobody there to answer", "SYNC-TODO: confirm project for <ID>",
                       "each remote that has the ref"):
            self.assertIn(phrase, bullet)

    def test_stale_copy_check_narrows_the_unattended_answer(self):
        bullet = self.where[self.where.index("- **Stale-copy check:**"):].split("\n\n")[0]
        for phrase in ("only when it bears on the item", "a path under the line's folder or with no paths",
                       "not one of this work tree's projects when the line is a `D`",
                       "Any other item goes where these rules give"):
            self.assertIn(phrase, bullet)

    def test_stale_copy_check_asks_about_a_path_it_cannot_read(self):
        bullet = self.where[self.where.index("- **Stale-copy check:**"):].split("\n\n")[0]
        self.assertIn("printed inside double quotes", bullet)
        self.assertIn("or the command fails", bullet)

    def test_spec_parent_search_reads_every_page(self):
        body = section(self.text, "## Publishing specs (to-spec)")
        bullet = next(l for l in body.splitlines() if l.startswith("- **Finding and reading a spec parent:**"))
        self.assertIn("read every page of results", bullet)
        self.assertLess(bullet.index("read every page of results"), bullet.index("When no parent exists"))

    def test_parent_is_defined_by_team_and_permalink(self):
        body = section(self.text, "## Publishing specs (to-spec)")
        self.assertIn("an issue on the configured team", body)
        self.assertNotIn("an issue in the configured project", body)
        self.assertIn("without regard to case", body)

    def test_no_sentence_says_the_configured_project(self):
        self.assertNotIn("the configured project", self.text)

    def test_creation_and_search_wording(self):
        self.assertIn('the project the rules under "Where issues live" give', self.text)
        self.assertIn("this repository's projects", self.text)

    def test_fallback_is_in_this_repository(self):
        body = section(self.text, "## How to talk to Linear")
        self.assertIn("this repository's `.scratch/", body)

    def test_retry_check_matches_title_and_parent(self):
        body = section(self.text, "## Retiring specs and plans")
        self.assertIn("whose preface names this parent issue's URL", body)
        self.assertNotIn("caught by title dedup", body)

    def test_inserted_sections(self):
        spine = read("templates/spine-section.linear.md")
        self.assertGreaterEqual(spine.count("for this repository"), 2)
        wayfinding = read("templates/wayfinding-section.linear.md")
        self.assertIn("this repository's projects", wayfinding)
        self.assertIn("confirmed with your human partner", wayfinding)
        self.assertNotIn("the configured project", wayfinding)

    def test_examples_carry_the_shared_line(self):
        for path in ("docs/examples/issue-tracker.simple.md", "docs/examples/issue-tracker.powertrain.md"):
            self.assertRegex(read(path), r"(?m)^- Shared with other repositories: `(yes|no)`$", path)


class GraphqlTest(unittest.TestCase):
    def setUp(self):
        self.text = read("references/graphql.md")

    def test_no_recipe_filters_by_team_key(self):
        self.assertNotIn('team: { key: { eq: "TEAM_KEY" } }', self.text)
        self.assertGreaterEqual(self.text.count('team: { id: { eq: "TEAM_ID" } }'), 6)

    def test_spec_parent_lookup_searches_the_team(self):
        body = section(self.text, "## Lifecycle reads")
        self.assertIn("containsIgnoreCase", body)
        self.assertNotIn('project: { id: { eq: "PROJECT_ID" } }, description:', body)

    def test_spec_parent_lookup_pages_to_the_end(self):
        body = section(self.text, "## Lifecycle reads")
        start = body.index("Spec-parent lookup")
        recipe = body[start:body.index("Incoming dependencies", start)]
        for phrase in ("first: 50, after: $after", "pageInfo { hasNextPage endCursor }", "Page to the end"):
            self.assertIn(phrase, recipe)

    def test_back_link_format(self):
        self.assertIn("Project spine (OWNER/NAME): LINK", self.text)
        self.assertNotIn("\\n\\nProject spine: LINK", self.text)

    def test_orientation_reads_what_the_tie_test_needs(self):
        body = section(self.text, "## Spine")
        for field in ("description", "parent { ", "attachments"):
            self.assertIn(field, body)

    def test_status_action_section_lists_the_new_reads(self):
        body = section(self.text, "## Status Action")
        self.assertIn("containsIgnoreCase", body)
        self.assertIn("once per project", body)

    def test_create_notes_pass_the_project(self):
        self.assertIn("this repository's projects", self.text)


class OrientationTest(unittest.TestCase):
    def setUp(self):
        self.text = read("skills/orient-spine/SKILL.md")

    def test_opening_step_and_question(self):
        self.assertIn("references/target-repo.md", self.text)
        self.assertIn("whether another repository was meant", self.text)

    def test_reads_every_project(self):
        for phrase in ("git ls-files ':(glob)**/linear-project.md'", "this repository's projects",
                       "`Project` column", "folder project not on entry branch: <path>",
                       "folder project missing here: <path>"):
            self.assertIn(phrase, self.text)
        self.assertNotIn("scoped to the home project", self.text)

    def test_a_removed_folder_file_gets_its_own_line(self):
        for phrase in (HISTORY_CHECK, "folder project removed on entry branch: <path>",
                       "git -c core.quotePath=false diff --no-renames --name-status",
                       "A path that printed inside double quotes, or a history check that fails, keeps the first line"):
            self.assertIn(phrase, self.text)

    def test_claim_check_in_a_shared_project(self):
        body = self.text[self.text.index("### 3. Claim check"):self.text.index("### 4.")]
        for phrase in ("claimed, no branch here", "/pull/", "path record", "`Spec:` permalink",
                       "team id"):
            self.assertIn(phrase, body)
        self.assertNotIn("assigned to the viewer", body)

    def test_offer_skips_the_neutral_class(self):
        body = self.text[self.text.index("### 6. Offers, after the briefing"):]
        self.assertIn("claimed, no branch here", body)

    def test_writes_nothing(self):
        self.assertIn("Writes nothing", self.text)


ROWS = ("| Folder projects / local |", "| Folder projects / entry branch |", "| Folder projects / team |",
        "| Folder projects / contract text |", "| Shared line / local |", "| Shared line / project |")


class ValidationTest(unittest.TestCase):
    def setUp(self):
        self.text = read("references/settings-validation.md")

    def row(self, name):
        return next(line for line in self.text.splitlines() if line.startswith(name))

    def test_rows_exist(self):
        for name in ROWS:
            self.assertIn(name, self.text)

    def test_results(self):
        self.assertIn("`N/A`", self.row(ROWS[0]))
        self.assertIn("`FAIL`", self.row(ROWS[0]))
        self.assertIn("listed as ignored", self.row(ROWS[0]))
        self.assertIn("`WARN`", self.row(ROWS[1]))
        self.assertIn("`FAIL`", self.row(ROWS[2]))
        self.assertIn("**Which project a new item goes to.**", self.row(ROWS[3]))
        self.assertIn("`FAIL`", self.row(ROWS[3]))
        self.assertIn("read as `no`", self.row(ROWS[4]))
        self.assertIn("nothing verifies it", self.row(ROWS[5]))

    def test_action_failure_lines_are_listed(self):
        body = section(self.text, "## Status Action reports")
        for line in ("folder project ignored: <path> (<reason>)", "folder project not found: <path>",
                     "run stopped: home project not found"):
            self.assertIn(line, body)

    def test_glossary_follows_the_new_rules(self):
        body = section(self.text, "## Status Action reports")
        self.assertNotIn("parent in the configured project", body)
        self.assertIn("neither followed nor reported", body)

    def test_skill_lists_the_rows_and_asks_for_its_repository(self):
        skill = read("skills/validate-linear-settings/SKILL.md")
        self.assertIn("Folder projects", skill)
        self.assertIn("Shared line", skill)
        self.assertIn("whether another repository was meant", skill)

    def test_skill_and_reference_agree_on_the_one_fetch(self):
        skill = read("skills/validate-linear-settings/SKILL.md")
        self.assertNotIn("needs no fetch", skill)
        self.assertIn('its only fetch is the one "Path checks"', skill)
        proc = subsection(self.text, "### Folder projects and shared lines")
        self.assertIn('the fetch under "Path checks"', proc)

    def test_entry_branch_row_tells_a_removed_file_from_an_added_one(self):
        self.assertIn(HISTORY_CHECK, self.row(ROWS[1]))
        self.assertIn("removed there", self.row(ROWS[1]))
        self.assertIn("nothing is waiting to land", self.row(ROWS[1]))
        self.assertIn("the two could not be told apart", self.row(ROWS[1]))
        self.assertNotIn("until it lands", self.row(ROWS[1]))

    def test_audit_reports_an_unclear_remote_and_asks_nothing(self):
        self.assertIn("a remote the audit cannot name: `UNVERIFIED`", self.row(ROWS[1]))
        proc = subsection(self.text, "### Folder projects and shared lines")
        self.assertIn("the audit asks nothing", proc)
        self.assertIn("Unknown remote/target scope remains unverified",
                      read("skills/validate-linear-settings/SKILL.md"))

    def test_entry_branch_scenario_covers_a_removed_file(self):
        case = next(l for l in read("tests/settings-validation-scenarios.md").splitlines()
                    if l.startswith("| 35. Folder projects / entry branch |"))
        for phrase in ("removed there", "more than one remote"):
            self.assertIn(phrase, case)

    def test_scenarios_cover_each_row(self):
        scenarios = read("tests/settings-validation-scenarios.md")
        for name in ROWS:
            self.assertIn(name.strip("| "), scenarios)


class SetupTest(unittest.TestCase):
    def setUp(self):
        self.text = read("skills/setup-linear-tracking/SKILL.md")

    def test_step_one_confirms_the_target(self):
        body = subsection(self.text, "### 1. Verify Linear access")
        self.assertIn("references/target-repo.md", body)
        self.assertIn("gets a yes before it provisions anything", body)

    def test_folder_step_follows_extra_projects(self):
        self.assertLess(self.text.index("### 5b. Offer extra work projects"),
                        self.text.index("### 5e. Offer folder projects"))
        body = subsection(self.text, "### 5e. Offer folder projects")
        for phrase in ("Default none", "same team", "references/folder-projects.md", "never infers",
                       "Shared with other repositories"):
            self.assertIn(phrase, body)

    def test_step_six_stages_and_lands_the_folder_files(self):
        body = subsection(self.text, "### 6. Write the config files")
        self.assertIn("{{PROJECT_SHARED}}", body)
        self.assertIn("linear-project.md", body)
        self.assertIn("contract-only PR", body)
        self.assertIn("any folder file", body)

    def test_common_mistakes_tells_extras_from_folder_projects(self):
        self.assertIn("a folder file is for creating", self.text.lower())


class MigrationTest(unittest.TestCase):
    def setUp(self):
        self.skill = read("skills/migrate-linear-tracking/SKILL.md")
        self.retrofit = read("references/migrate-retrofit.md")
        self.detection = section(self.retrofit, "## Detection")

    def test_two_named_edit_sets(self):
        for phrase in ("**Target-repository text.**", "**Folder project text.**",
                       "SYNC-TODO: target repository text not installed",
                       "SYNC-TODO: folder project text not installed",
                       "**Which project a new item goes to.**"):
            self.assertIn(phrase, self.detection)

    def test_extras_edit_carries_the_line_alone(self):
        line = next(l for l in self.detection.splitlines() if "Also works issues from" in l and l.startswith("- "))
        self.assertNotIn("home-project paragraph", line)
        self.assertIn("the line alone", line)

    def test_never_a_folder_file_without_its_edit_set(self):
        self.assertIn("never writes a folder file unless the folder-project edit set", self.retrofit)
        self.assertIn("never moves an issue", self.retrofit)

    def test_landing_order_and_inventory(self):
        landing = next(l for l in self.detection.splitlines() if l.startswith("- Landing order:"))
        self.assertIn("any folder file", landing)
        inventory = section(self.retrofit, "## Inventory")
        for phrase in ("folder project", "team's id", "this repository's projects"):
            self.assertIn(phrase, inventory)

    def test_skill(self):
        for phrase in ("references/target-repo.md", "{{PROJECT_SHARED}}", "linear-project.md",
                       "any folder file", "contract-only PR"):
            self.assertIn(phrase, self.skill)
        self.assertNotIn("issues created in the configured project", self.skill)

    def test_import_lanes_follow_the_routing_rule(self):
        for path in ("references/migrate-scratch.md", "references/migrate-superpowers.md"):
            text = read(path)
            self.assertNotIn("n the configured project", text, path)
        self.assertIn("Project: <name> (id <id>)", read("references/migrate-scratch.md"))


if __name__ == "__main__":
    unittest.main()
