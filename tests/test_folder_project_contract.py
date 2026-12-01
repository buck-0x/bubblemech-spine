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
DASHES = (chr(0x2014), chr(0x2013))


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
                       "git diff --name-status <remote>/<entry branch> -- ':(glob)**/linear-project.md'",
                       "# Linear project for this folder", "SYNC-TODO: confirm project for <ID>",
                       "Project: <name> (id <id>)", "SYNC-TODO: folder project text not installed"):
            self.assertIn(phrase, self.text)

    def test_stale_copy_check_asks_on_d_and_m_not_a(self):
        body = section(self.text, "## Which copy applies")
        for phrase in ("`D`", "`M`", "`A`", "no question is asked", "one local read with no fetch"):
            self.assertIn(phrase, body)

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


if __name__ == "__main__":
    unittest.main()
