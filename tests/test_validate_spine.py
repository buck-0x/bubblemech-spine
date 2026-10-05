import pathlib
import subprocess
import tempfile
import unittest


VALIDATOR = pathlib.Path(__file__).resolve().parents[1] / "templates/validate-spine.py"


class SpineValidationTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.repo = pathlib.Path(self.tmp.name)
        self.git("init", "-q")
        self.git("config", "user.email", "test@example.com")
        self.git("config", "user.name", "Test")
        self.write("docs/agents/spine.md", self.spine("1.0.0", ""))
        self.write("docs/agents/spine-log.md", "# Spine log\n\n## 2026-01-01 · 1.0.0 · ratified\n\n- Ratified.\n")
        self.write("AGENTS.md", self.block("1.0.0"))
        self.commit()
        self.base = self.git("rev-parse", "HEAD").strip()

    def git(self, *args):
        return subprocess.check_output(["git", *args], cwd=self.repo, text=True)

    def write(self, path, content):
        target = self.repo / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content)

    def commit(self):
        self.git("add", "-A")
        self.git("commit", "-qm", "fixture")

    def spine(self, version, extra):
        return (f"# Spine: Test\n\nVersion: {version} | Ratified: 2026-01-01 | Last amended: 2026-01-02\n"
                "\n## Purpose and success\n\n- **P-1.** Do one thing.\n"
                "\n## Constraints and non-goals\n\n- **C-1.** Stay small.\n"
                f"\n## Architecture\n\n- **A-1.** Core.\n{extra}"
                "\n## Vocabulary\n\nNone ratified yet.\n"
                "\n## Working agreements\n\n- **W-1.** Follow AGENTS.md.\n")

    def block(self, version):
        return (f"<!-- spine:begin generated from docs/agents/spine.md version {version} -->\n"
                "## Purpose and success\n- P-1. Do one thing.\n"
                "## Constraints and non-goals\n- C-1. Stay small.\n"
                "<!-- spine:end -->\n")

    def amend(self, version="1.1.0", extra="- **A-2.** New part.\n", bullet="- Added A-2: New part.\n"):
        self.write("docs/agents/spine.md", self.spine(version, extra))
        self.write("docs/agents/spine-log.md", "# Spine log\n\n## 2026-01-01 · 1.0.0 · ratified\n\n- Ratified.\n"
                   f"\n## 2026-01-02 · {version} · human request\n\n{bullet}- Why: requested.\n")
        self.write("AGENTS.md", self.block(version))
        self.commit()

    def validate(self, mode=None):
        command = ["python3", str(VALIDATOR), self.base, "HEAD"]
        if mode:
            command.append(mode)
        return subprocess.run(command, cwd=self.repo,
                              text=True, capture_output=True)

    def test_valid_add(self):
        self.amend()
        self.assertEqual(self.validate().returncode, 0, self.validate().stderr)

    def test_pull_request_reallocates_after_default_advances(self):
        self.amend()
        first = self.git("rev-parse", "HEAD").strip()
        first_log = (self.repo / "docs/agents/spine-log.md").read_text()
        self.git("checkout", "-qb", "second-amendment", self.base)
        self.amend(extra="- **A-2.** Another part.\n", bullet="- Added A-2: Another part.\n")
        result = self.validate("--pull-request")
        self.assertEqual(result.returncode, 0, result.stderr)

        self.base = first
        self.assertNotEqual(self.validate("--pull-request").returncode, 0)
        self.git("checkout", "-qb", "refreshed-amendment", first)
        self.write("docs/agents/spine.md", self.spine(
            "1.2.0", "- **A-2.** New part.\n- **A-3.** Another part.\n"))
        self.write("docs/agents/spine-log.md", first_log +
                   "\n## 2026-01-03 · 1.2.0 · human request\n\n"
                   "- Added A-3: Another part.\n- Why: requested.\n")
        self.write("AGENTS.md", self.block("1.2.0"))
        self.commit()
        result = self.validate("--pull-request")
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_duplicate_id(self):
        self.amend(extra="- **A-1.** Duplicate.\n")
        self.assertNotEqual(self.validate().returncode, 0)

    def test_skipped_id(self):
        self.amend(extra="- **A-3.** Gap.\n", bullet="- Added A-3: Gap.\n")
        self.assertNotEqual(self.validate().returncode, 0)

    def test_stale_version(self):
        self.amend(version="1.0.0")
        self.assertNotEqual(self.validate().returncode, 0)

    def test_missing_log_bullet(self):
        self.amend(bullet="- Accepted drift, no spine change: unrelated.\n")
        self.assertNotEqual(self.validate().returncode, 0)

    def test_old_log_changed(self):
        self.amend()
        path = self.repo / "docs/agents/spine-log.md"
        path.write_text(path.read_text().replace("Ratified.", "Rewritten."))
        self.commit()
        self.assertNotEqual(self.validate().returncode, 0)

    def test_block_mismatch(self):
        self.amend()
        self.write("AGENTS.md", self.block("1.0.0"))
        self.commit()
        self.assertNotEqual(self.validate().returncode, 0)

    def test_unrelated_path(self):
        self.amend()
        self.write("other.txt", "unrelated")
        self.commit()
        self.assertNotEqual(self.validate().returncode, 0)
        self.assertEqual(self.validate("--queue").returncode, 0)

    def test_unrelated_pr_passes(self):
        self.write("other.txt", "unrelated")
        self.commit()
        self.assertEqual(self.validate("--pull-request").returncode, 0)

    def test_ratification_bootstrap(self):
        self.git("rm", "-q", "docs/agents/spine.md", "docs/agents/spine-log.md", "AGENTS.md")
        self.commit()
        self.base = self.git("rev-parse", "HEAD").strip()
        self.write("docs/agents/spine.md", self.spine("1.0.0", ""))
        self.write("docs/agents/spine-log.md", "# Spine log\n\n## 2026-01-01 · 1.0.0 · ratified\n\n- Ratified.\n")
        self.write("AGENTS.md", self.block("1.0.0"))
        self.write("docs/agents/issue-tracker.md", "tracking contract")
        self.commit()
        self.assertEqual(self.validate("--pull-request").returncode, 0, self.validate("--pull-request").stderr)

    def test_supersede_and_split(self):
        self.write("docs/agents/spine.md", self.spine("1.1.0", "").replace(
            "- **A-1.** Core.", "See docs/agents/spine/architecture.md"))
        self.write("docs/agents/spine/architecture.md", "# Architecture\n\n- **A-1.** Core. (superseded by A-2 on 2026-01-02)\n- **A-2.** Replacement.\n")
        self.write("docs/agents/spine-log.md", "# Spine log\n\n## 2026-01-01 · 1.0.0 · ratified\n\n- Ratified.\n\n## 2026-01-02 · 1.1.0 · human request\n\n- Superseded A-1 by A-2: replaced.\n- Why: requested.\n")
        self.write("AGENTS.md", self.block("1.1.0"))
        self.commit()
        self.assertEqual(self.validate().returncode, 0, self.validate().stderr)

    def test_split_only(self):
        self.write("docs/agents/spine.md", self.spine("1.0.1", "").replace(
            "- **A-1.** Core.", "See docs/agents/spine/architecture.md"))
        self.write("docs/agents/spine/architecture.md", "# Architecture\n\n- **A-1.** Core.\n")
        self.write("docs/agents/spine-log.md", "# Spine log\n\n## 2026-01-01 · 1.0.0 · ratified\n\n- Ratified.\n\n## 2026-01-02 · 1.0.1 · split\n\n- Split sections into docs/agents/spine/ (file exceeded 300 lines).\n- Why: size.\n")
        self.write("AGENTS.md", self.block("1.0.1"))
        self.commit()
        self.assertEqual(self.validate().returncode, 0, self.validate().stderr)


if __name__ == "__main__":
    unittest.main()
