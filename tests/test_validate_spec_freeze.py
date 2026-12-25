import pathlib
import subprocess
import sys
import tempfile
import unittest


VALIDATOR = pathlib.Path(__file__).resolve().parents[1] / "templates/validate-spec-freeze.py"
SPEC = "docs/specs/2026-01-01-feature.md"
BODY = ("# Feature\n\nDate: 2026-01-01\n\n## Problem\n\nSlow.\n\n## Solution\n\n"
        "```markdown\n## Deviations\n```\n\nRetry with backoff.\n")


class SpecFreezeTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.repo = pathlib.Path(self.tmp.name)
        self.git("init", "-q")
        self.git("config", "user.email", "test@example.com")
        self.git("config", "user.name", "Test")
        self.base = self.commit(SPEC, BODY)

    def git(self, *args):
        return subprocess.check_output(["git", *args], cwd=self.repo, text=True)

    def commit(self, path, content):
        target = self.repo / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content)
        self.git("add", "-A")
        self.git("commit", "-qm", "fixture")
        return self.git("rev-parse", "HEAD").strip()

    def run_check(self):
        return subprocess.run([sys.executable, str(VALIDATOR), self.base, "HEAD"],
                              cwd=self.repo, capture_output=True, text=True)

    def test_allows_deviations_header_and_blank_line_changes(self):
        self.commit(SPEC, BODY.replace("Date: 2026-01-01", "Date: 2026-01-01\nStatus: in flight")
                    .replace("\n## Solution", "\n\n## Solution")
                    + "\n## Deviations\n\n- **Changed.** Fixed retry. Issue: ENG-1.\n")
        self.assertEqual(self.run_check().returncode, 0)

    def test_rejects_frozen_region_edit(self):
        self.commit(SPEC, BODY.replace("Slow.", "Fast."))
        result = self.run_check()
        self.assertEqual(result.returncode, 1)
        self.assertIn(SPEC, result.stdout)

    def test_fenced_deviations_heading_does_not_end_the_region(self):
        self.commit(SPEC, BODY.replace("Retry with backoff.", "Retry once."))
        self.assertEqual(self.run_check().returncode, 1)

    def test_ignores_new_deleted_and_non_spec_files(self):
        self.commit("docs/superpowers/specs/new.md", "# New\n\n## Problem\n\nX.\n")
        self.commit("docs/notes.md", "## Problem\n\nChanged freely.\n")
        (self.repo / SPEC).unlink()
        self.commit("README.md", "retired\n")
        self.assertEqual(self.run_check().returncode, 0)

    def test_rejects_edit_under_superpowers_specs(self):
        path = "docs/superpowers/specs/design.md"
        self.base = self.commit(path, "# D\n\n## Goal\n\nA.\n")
        self.commit(path, "# D\n\n## Goal\n\nB.\n")
        self.assertEqual(self.run_check().returncode, 1)

    def test_rejects_edit_in_spec_with_non_ascii_name(self):
        path = "docs/specs/2026-01-01-caf\u00e9.md"
        self.base = self.commit(path, BODY)
        self.commit(path, BODY.replace("Slow.", "Fast."))
        result = self.run_check()
        self.assertEqual(result.returncode, 1)
        self.assertIn(path, result.stdout)

    def test_rejects_edit_in_renamed_spec_and_allows_plain_rename(self):
        renamed = "docs/specs/2026-01-01-renamed.md"
        self.git("mv", SPEC, renamed)
        self.commit("README.md", "moved\n")
        self.assertEqual(self.run_check().returncode, 0)
        self.commit(renamed, BODY.replace("Slow.", "Fast."))
        result = self.run_check()
        self.assertEqual(result.returncode, 1)
        self.assertIn(renamed, result.stdout)

    def test_fence_with_info_string_does_not_close_a_block(self):
        body = "# F\n\n## Problem\n\n````markdown\n```python\n## Deviations\n````\n\n## Solution\n\nA.\n"
        path = "docs/specs/nested.md"
        self.base = self.commit(path, body)
        self.commit(path, body.replace("A.", "B."))
        self.assertEqual(self.run_check().returncode, 1)


if __name__ == "__main__":
    unittest.main()
