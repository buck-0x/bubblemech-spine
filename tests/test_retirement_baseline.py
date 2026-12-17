"""Runs the retirement check's baseline and frozen-region commands as the contract template prints them."""

import os
import pathlib
import re
import subprocess
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
LINE = next(l for l in (ROOT / "templates/issue-tracker.linear.md").read_text().splitlines()
            if "Frozen-region check" in l)
FIND = re.search(r"`(TZ=UTC0 git .*?END\{print r\}')`", LINE)[1]
DIFF = re.search(r"`(diff -B .*?<spec path>\))`", LINE)[1]


class RenamedSpecBaselineTest(unittest.TestCase):
    """The spec is edited, the parent issue is created, then the spec is renamed."""

    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.repo = cls.tmp.name
        (pathlib.Path(cls.repo) / "docs/specs").mkdir(parents=True)
        cls.git("init", "-q")
        body = "# Feature\n\n## Problem\n" + "".join(f"line {i}\n" for i in range(40))
        cls.commit("2026-01-01T00:00:00Z", "add", old=body)
        cls.commit("2026-01-02T00:00:00Z", "review edit", old=body + "review edit\n")
        cls.git("mv", "docs/specs/old.md", "docs/specs/new.md")
        cls.commit("2026-01-04T00:00:00Z", "rename")
        cls.commit("2026-01-05T00:00:00Z", "deviation",
                   new=body + "review edit\n\n## Deviations\n\n- **Added: x.** Why: y.\n")

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    @classmethod
    def git(cls, *args):
        env = {**os.environ, "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1"}
        return subprocess.run(["git", "-c", "user.email=t@example.com", "-c", "user.name=T",
                               "-c", "commit.gpgsign=false", *args], cwd=cls.repo, env=env,
                              check=True, capture_output=True, text=True).stdout

    @classmethod
    def commit(cls, date, message, **files):
        for name, text in files.items():
            (pathlib.Path(cls.repo) / f"docs/specs/{name}.md").write_text(text)
        cls.git("add", "-A")
        os.environ.update(GIT_AUTHOR_DATE=date, GIT_COMMITTER_DATE=date)
        try:
            cls.git("commit", "-qm", message)
        finally:
            del os.environ["GIT_AUTHOR_DATE"], os.environ["GIT_COMMITTER_DATE"]

    def bash(self, command):
        return subprocess.run(["bash", "-c", command], cwd=self.repo, capture_output=True, text=True)

    def baseline(self, created_at):
        command = FIND.replace("<spec path>", "docs/specs/new.md").replace("<parent createdAt>", created_at)
        sha, _, path = self.bash(command).stdout.strip().partition(":")
        return self.git("log", "-1", "--format=%s", sha).strip(), path

    def frozen_diff(self, created_at):
        sha_path = self.bash(FIND.replace("<spec path>", "docs/specs/new.md")
                             .replace("<parent createdAt>", created_at)).stdout.strip()
        result = self.bash(DIFF.replace("<baseline sha>:<path at that commit>", sha_path)
                           .replace("<spec path>", "docs/specs/new.md"))
        self.assertEqual(result.stderr, "")
        return result.stdout

    def test_baseline_before_a_rename_keeps_the_old_path(self):
        self.assertEqual(self.baseline("2026-01-03T00:00:00.000Z"), ("review edit", "docs/specs/old.md"))

    def test_a_commit_in_the_same_second_as_the_parent_counts_as_before_it(self):
        # Git prints whole seconds and Linear milliseconds; a trailing Z on Git's side sorts after ".500Z".
        self.assertEqual(self.baseline("2026-01-02T00:00:00.500Z"), ("review edit", "docs/specs/old.md"))

    def test_baseline_at_the_rename_takes_the_new_path(self):
        self.assertEqual(self.baseline("2026-01-04T12:00:00.000Z"), ("rename", "docs/specs/new.md"))

    def test_spec_committed_after_the_parent_falls_back_to_the_first_commit(self):
        self.assertEqual(self.baseline("2025-06-01T00:00:00.000Z"), ("add", "docs/specs/old.md"))

    def test_review_edits_before_the_parent_are_not_reported(self):
        self.assertEqual(self.frozen_diff("2026-01-03T00:00:00.000Z"), "")

    def test_an_edit_after_the_baseline_is_reported(self):
        self.assertIn("> review edit", self.frozen_diff("2025-06-01T00:00:00.000Z"))

    def test_the_template_names_the_unreadable_baseline_report(self):
        self.assertIn("SYNC-TODO: spec baseline unreadable for <spec path>", LINE)
        self.assertNotIn("--follow -1 --before", LINE)


if __name__ == "__main__":
    unittest.main()
