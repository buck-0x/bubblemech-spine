"""Folder project files for the status Action (templates/status_action.py): which files count."""

import pathlib
import sys
import unittest


ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "templates"))

import status_action as sa  # noqa: E402

VALID = ("# Linear project for this folder\n\nText.\n\n- Project: `Design System` (id `proj-ds`)\n"
         "- Shared with other repositories: `no`\n")


def folder(project="proj-ds", shared="`no`", name="Design System"):
    return VALID.replace("proj-ds", project).replace("`no`", shared).replace("Design System", name)


class FolderProjectsTest(unittest.TestCase):
    def test_usable_files_in_path_order(self):
        found, lines = sa.folder_projects({"ui/linear-project.md": folder(),
                                           "apps/web/linear-project.md": folder("proj-web", "`yes`")})
        self.assertEqual(found, [sa.FolderProject("apps/web/linear-project.md", "proj-web", True),
                                 sa.FolderProject("ui/linear-project.md", "proj-ds", False)])
        self.assertEqual(lines, [])

    def test_a_file_without_the_heading_is_somebody_elses(self):
        self.assertEqual(sa.folder_projects({"docs/vendor/linear-project.md": "# Notes\n\n- Project: x\n"}), ([], []))

    def test_the_heading_must_open_the_file(self):
        quoted = "# Notes\n\nThe template starts like this:\n\n" + VALID
        self.assertEqual(sa.folder_projects({"docs/linear-project.md": quoted}), ([], []))
        found, lines = sa.folder_projects({"ui/linear-project.md": "\n\n" + VALID.replace("folder\n", "folder  \n", 1)})
        self.assertEqual(([f.project_id for f in found], lines), (["proj-ds"], []))

    def test_each_unusable_file_gives_its_failure_line(self):
        found, lines = sa.folder_projects({
            "linear-project.md": folder(),
            "ui/linear-project.md": folder(),
            "ui/kit/linear-project.md": folder("proj-kit"),
            "api/linear-project.md": "# Linear project for this folder\n\nNo list here.\n",
            "web/linear-project.md": folder("{{FOLDER_PROJECT_ID}}", name="{{FOLDER_PROJECT_NAME}}"),
        })
        self.assertEqual([f.path for f in found], ["ui/linear-project.md"])
        self.assertEqual(lines, [
            "folder project ignored: api/linear-project.md (no project line)",
            "folder project ignored: linear-project.md (at the repository root)",
            "folder project ignored: ui/kit/linear-project.md (nested under ui/linear-project.md)",
            "folder project ignored: web/linear-project.md (placeholder values)",
        ])

    def test_nesting_is_judged_against_an_unusable_outer_file_too(self):
        _, lines = sa.folder_projects({"ui/linear-project.md": "# Linear project for this folder\n",
                                       "ui/kit/linear-project.md": folder("proj-kit")})
        self.assertEqual(lines, ["folder project ignored: ui/kit/linear-project.md (nested under ui/linear-project.md)",
                                 "folder project ignored: ui/linear-project.md (no project line)"])

    def test_the_nearest_outer_file_is_named(self):
        _, lines = sa.folder_projects({"a/linear-project.md": folder(), "a/b/linear-project.md": folder("proj-b"),
                                       "a/b/c/linear-project.md": folder("proj-c")})
        self.assertEqual(lines, ["folder project ignored: a/b/c/linear-project.md (nested under a/b/linear-project.md)",
                                 "folder project ignored: a/b/linear-project.md (nested under a/linear-project.md)"])

    def test_a_sibling_with_a_shared_prefix_is_not_nested(self):
        found, lines = sa.folder_projects({"ui/linear-project.md": folder(),
                                           "ui-kit/linear-project.md": folder("proj-kit")})
        self.assertEqual((len(found), lines), (2, []))

    def test_shared_reads_like_the_contract_line(self):
        for value, expected in (("`yes`", True), ("YES", True), ("`no`", False), ("`maybe`", False)):
            found, _ = sa.folder_projects({"ui/linear-project.md": folder(shared=value)})
            self.assertEqual(found[0].shared, expected, value)
        found, _ = sa.folder_projects({"ui/linear-project.md": VALID.split("- Shared")[0]})
        self.assertFalse(found[0].shared)

    def test_a_failure_line_never_quotes_the_file(self):
        _, lines = sa.folder_projects({"ui/linear-project.md": "# Linear project for this folder\n\nsecret words\n"})
        self.assertNotIn("secret", lines[0])


if __name__ == "__main__":
    unittest.main()
