import pathlib
import re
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
        self.start = self.base = self.git("rev-parse", "HEAD").strip()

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

    def validate(self, mode=None, *extra):
        command = ["python3", str(VALIDATOR), self.base, "HEAD"]
        if mode:
            command.append(mode)
        command.extend(extra)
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

    def with_tracking_block(self, text, spine_block=None):
        """AGENTS.md as setup writes it: the spine block plus the linear-tracking block."""
        return ((spine_block or self.block("1.0.0")) + "\n<!-- linear-tracking:begin -->\n"
                f"{text}\n<!-- linear-tracking:end -->\n")

    def rebase_on_tracking_block(self):
        self.write("AGENTS.md", self.with_tracking_block("Track work in Linear."))
        self.commit()
        self.base = self.git("rev-parse", "HEAD").strip()

    def test_tracking_block_edit_is_not_an_amendment(self):
        self.rebase_on_tracking_block()
        self.write("AGENTS.md", self.with_tracking_block("Track work in Linear; see the contract."))
        self.commit()
        result = self.validate("--pull-request")
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_tracking_block_and_contract_edit_passes(self):
        self.rebase_on_tracking_block()
        self.write("AGENTS.md", self.with_tracking_block("Track work in Linear; see the contract."))
        self.write("docs/agents/issue-tracker.md", "tracking contract, revised")
        self.commit()
        result = self.validate("--pull-request")
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_spine_block_edit_without_log_entry_fails(self):
        self.rebase_on_tracking_block()
        self.write("AGENTS.md", self.with_tracking_block(
            "Track work in Linear.", self.block("1.0.0").replace("Stay small.", "Stay tiny.")))
        self.commit()
        self.assertNotEqual(self.validate("--pull-request").returncode, 0)

    def test_removed_spine_end_marker_fails(self):
        self.rebase_on_tracking_block()
        self.write("AGENTS.md", self.with_tracking_block(
            "Track work in Linear.", self.block("1.0.0").replace("<!-- spine:end -->\n", "")))
        self.commit()
        self.assertNotEqual(self.validate("--pull-request").returncode, 0)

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

    def wrap_constraint(self, *continuation, version="1.0.0"):
        """C-1 continued on later lines in the spine, and its one-line form in the excerpt."""
        self.write("docs/agents/spine.md", self.spine(version, "").replace(
            "Stay small.\n", "Stay small\n" + "".join(f"{line}\n" for line in continuation)))
        self.write("AGENTS.md", self.block(version).replace(
            "Stay small.", " ".join(["Stay small", *(line.strip() for line in continuation if line)])))

    def log_patch(self, bullet):
        path = self.repo / "docs/agents/spine-log.md"
        path.write_text(path.read_text() + f"\n## 2026-01-02 · 1.0.1 · human request\n\n{bullet}- Why: requested.\n")

    def assert_rejected(self, message, mode=None):
        result = self.validate(mode)
        self.assertEqual(result.returncode, 1, result.stdout)
        self.assertIn(message, result.stderr)

    def test_wrapped_statement_edit_needs_its_log_bullet(self):
        # Indented, unindented, and after a blank line: each still belongs to C-1 in Markdown.
        for before, after in ((["  and safe."], ["  and quick."]), (["and safe."], ["and quick."]),
                              (["", "  and safe."], ["", "  and quick."]), (["  and safe."], [])):
            with self.subTest(before=before, after=after):
                self.git("checkout", "-q", "--detach", self.start)
                self.wrap_constraint(*before)
                self.commit()
                self.base = self.git("rev-parse", "HEAD").strip()
                self.wrap_constraint(*after, version="1.0.1")
                self.log_patch("- Regenerated AGENTS.md block.\n")
                self.commit()
                self.assert_rejected("existing C-1 changed without a valid edit")
                self.git("reset", "-q", "--hard", self.base)
                self.wrap_constraint(*after, version="1.0.1")
                self.log_patch("- Edited C-1: reworded.\n")
                self.commit()
                result = self.validate()
                self.assertEqual(result.returncode, 0, result.stderr)

    def test_rewrapping_alone_is_not_an_edit(self):
        self.wrap_constraint("  and safe.")
        self.commit()
        self.base = self.git("rev-parse", "HEAD").strip()
        self.wrap_constraint("  and", "  safe.", version="1.0.1")
        self.log_patch("- Regenerated AGENTS.md block.\n")
        self.commit()
        result = self.validate()
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_excerpt_continuation_line_must_match(self):
        self.amend()
        self.write("AGENTS.md", self.block("1.1.0").replace("Stay small.\n", "Stay small.\n  Unless rushed.\n"))
        self.commit()
        self.assert_rejected("AGENTS.md C- lines do not match live spine")

    def test_ratification_checks_the_excerpt(self):
        good = self.block("1.0.0")
        self.git("rm", "-q", "docs/agents/spine.md", "docs/agents/spine-log.md", "AGENTS.md")
        self.commit()
        self.base = self.git("rev-parse", "HEAD").strip()
        self.git("checkout", "-q", self.start, "--", ".")
        for name, block, message in (
                ("missing line", good.replace("- C-1. Stay small.\n", ""), "C- lines do not match live spine"),
                ("stale line", good.replace("Do one thing.", "Do two things."), "P- lines do not match live spine"),
                ("no end marker", good.replace("<!-- spine:end -->\n", ""), "block version or markers mismatch")):
            with self.subTest(name):
                self.write("AGENTS.md", block)
                self.commit()
                self.assert_rejected(message, "--pull-request")

    def test_supersede_and_split(self):
        self.write("docs/agents/spine.md", self.spine("1.1.0", "").replace(
            "- **A-1.** Core.", "See docs/agents/spine/architecture.md"))
        self.write("docs/agents/spine/architecture.md", "# Architecture\n\n- **A-1.** Core. (superseded by A-2 on 2026-01-02)\n- **A-2.** Replacement.\n")
        self.write("docs/agents/spine-log.md", "# Spine log\n\n## 2026-01-01 · 1.0.0 · ratified\n\n- Ratified.\n\n## 2026-01-02 · 1.1.0 · human request\n\n- Superseded A-1 by A-2: replaced.\n- Why: requested.\n")
        self.write("AGENTS.md", self.block("1.1.0"))
        self.commit()
        self.assertEqual(self.validate().returncode, 0, self.validate().stderr)

    def test_supersession_names_one_replacement_in_statement_and_log(self):
        # A-1's suffix names A-2; the log bullet must name A-2 too, not the other new statement.
        for name, bullets, valid in (
                ("log names the other new ID", "- Added A-2: New part.\n- Superseded A-1 by A-3: replaced.\n", False),
                ("log names the same ID", "- Superseded A-1 by A-2: replaced.\n- Added A-3: Other part.\n", True),
                ("two bullets for A-1", "- Superseded A-1 by A-2: replaced.\n- Superseded A-1 by A-3: replaced.\n", False)):
            with self.subTest(name):
                self.write("docs/agents/spine.md", self.spine("1.1.0", "- **A-2.** New part.\n- **A-3.** Other part.\n").replace(
                    "- **A-1.** Core.", "- **A-1.** Core. (superseded by A-2 on 2026-01-02)"))
                self.write("docs/agents/spine-log.md", "# Spine log\n\n## 2026-01-01 · 1.0.0 · ratified\n\n- Ratified.\n"
                           f"\n## 2026-01-02 · 1.1.0 · human request\n\n{bullets}- Why: requested.\n")
                self.write("AGENTS.md", self.block("1.1.0"))
                self.commit()
                if valid:
                    result = self.validate()
                    self.assertEqual(result.returncode, 0, result.stderr)
                else:
                    self.assert_rejected("existing A-1 changed without a valid edit, withdrawal, or supersession")

    def test_split_only(self):
        self.write("docs/agents/spine.md", self.spine("1.0.1", "").replace(
            "- **A-1.** Core.", "See docs/agents/spine/architecture.md"))
        self.write("docs/agents/spine/architecture.md", "# Architecture\n\n- **A-1.** Core.\n")
        self.write("docs/agents/spine-log.md", "# Spine log\n\n## 2026-01-01 · 1.0.0 · ratified\n\n- Ratified.\n\n## 2026-01-02 · 1.0.1 · split\n\n- Split sections into docs/agents/spine/ (file exceeded 300 lines).\n- Why: size.\n")
        self.write("AGENTS.md", self.block("1.0.1"))
        self.commit()
        self.assertEqual(self.validate().returncode, 0, self.validate().stderr)

    ROW = "| V-1 | Widget | A part. | label | `widget/` |\n"
    ROWS = "| ID | Term | Means here | In Linear | In code |\n|---|---|---|---|---|\n" + ROW

    def log_entry(self, version, bullets):
        self.write("docs/agents/spine-log.md", "# Spine log\n\n## 2026-01-01 · 1.0.0 · ratified\n\n- Ratified.\n"
                   f"\n## 2026-01-02 · {version} · human request\n\n{bullets}- Why: requested.\n")

    def rebase_on(self, spine):
        """Make spine (at 1.0.0) the base the next amendment is checked against."""
        self.write("docs/agents/spine.md", spine)
        self.commit()
        self.base = self.git("rev-parse", "HEAD").strip()

    def vocabulary(self, version, rows):
        return self.spine(version, "").replace("None ratified yet.\n", rows)

    def retire_row(self, row, added="", bullets="- Withdrew V-1: unused.\n"):
        self.git("reset", "-q", "--hard", self.base)
        self.write("docs/agents/spine.md", self.vocabulary("1.1.0", self.ROWS.replace(self.ROW, row) + added))
        self.log_entry("1.1.0", bullets)
        self.write("AGENTS.md", self.block("1.1.0"))
        self.commit()
        return self.validate()

    def test_vocabulary_row_retires_inside_its_last_cell_or_after_it(self):
        # Inside the last cell the table renders the marker; after the closing pipe stays valid for existing spines.
        self.rebase_on(self.vocabulary("1.0.0", self.ROWS))
        new = "| V-2 | Sprocket | A part. | label | `sprocket/` |\n"
        superseded = "- Superseded V-1 by V-2: renamed.\n"
        for name, row, added, bullets in (
                ("withdrawn inside", self.ROW.replace(" |\n", " (withdrawn 2026-01-02) |\n"), "", "- Withdrew V-1: unused.\n"),
                ("withdrawn after", self.ROW.replace(" |\n", " | (withdrawn 2026-01-02)\n"), "", "- Withdrew V-1: unused.\n"),
                ("superseded inside", self.ROW.replace(" |\n", " (superseded by V-2 on 2026-01-02) |\n"), new, superseded),
                ("superseded after", self.ROW.replace(" |\n", " | (superseded by V-2 on 2026-01-02)\n"), new, superseded)):
            with self.subTest(name):
                result = self.retire_row(row, added, bullets)
                self.assertEqual(result.returncode, 0, result.stderr)

    def test_vocabulary_row_retirement_cannot_reword_the_row(self):
        self.rebase_on(self.vocabulary("1.0.0", self.ROWS))
        for name, row in (
                ("cell reworded", self.ROW.replace("`widget/` |\n", "`gadget/` (withdrawn 2026-01-02) |\n")),
                ("marker in an earlier cell", self.ROW.replace("A part.", "A part. (withdrawn 2026-01-02)"))):
            with self.subTest(name):
                result = self.retire_row(row)
                self.assertEqual(result.returncode, 1, result.stdout)
                self.assertIn("existing V-1 changed without a valid edit, withdrawal, or supersession", result.stderr)

    def test_edited_bullet_cannot_retire_a_statement(self):
        # Logged as an edit, a retirement would skip its version bump and leave the excerpt unseen.
        for name, version, spine, block, bullets in (
                ("withdrawn", "1.0.1",
                 self.spine("1.0.1", "").replace("Do one thing.", "Do one thing. (withdrawn 2026-01-02)"),
                 self.block("1.0.1").replace("- P-1. Do one thing.", "- None ratified yet."),
                 "- Edited P-1: retired.\n"),
                ("superseded", "1.1.0",
                 self.spine("1.1.0", "").replace("Do one thing.", "Do one thing. (superseded by P-2 on 2026-01-02)\n- **P-2.** Do two things."),
                 self.block("1.1.0").replace("- P-1. Do one thing.", "- P-2. Do two things."),
                 "- Edited P-1: replaced.\n- Added P-2: Do two things.\n")):
            with self.subTest(name):
                self.git("reset", "-q", "--hard", self.base)
                self.write("docs/agents/spine.md", spine)
                self.log_entry(version, bullets)
                self.write("AGENTS.md", block)
                self.commit()
                self.assert_rejected("existing P-1 changed without a valid edit, withdrawal, or supersession")

    def test_edited_bullet_cannot_revive_a_retired_statement(self):
        # Losing the marker under an edit would put a retired statement back in force at a patch bump.
        for name, key, text, retired, amended, valid in (
                ("withdrawn", "P-1", "Do one thing.", "Do one thing. (withdrawn 2026-01-01)", "Do one thing.", False),
                ("superseded", "A-1", "Core.", "Core. (superseded by A-2 on 2026-01-01)\n- **A-2.** New core.",
                 "Core.\n- **A-2.** New core.", False),
                ("reworded, still retired", "A-1", "Core.", "Core. (withdrawn 2026-01-01)", "Kernel. (withdrawn 2026-01-01)", True)):
            with self.subTest(name):
                self.git("reset", "-q", "--hard", self.start)
                self.rebase_on(self.spine("1.0.0", "").replace(text, retired))
                self.write("docs/agents/spine.md", self.spine("1.0.1", "").replace(text, amended))
                self.log_entry("1.0.1", f"- Edited {key}: reworded.\n")
                self.write("AGENTS.md", self.block("1.0.1"))
                self.commit()
                if valid:
                    result = self.validate()
                    self.assertEqual(result.returncode, 0, result.stderr)
                else:
                    self.assert_rejected(f"existing {key} changed without a valid edit, withdrawal, or supersession")

    def test_excerpt_holds_one_line_per_statement(self):
        # Agents read both lines, so one that differs from the spine must not pass behind one that matches.
        self.amend()
        for first in ("Do anything.", "Do one thing."):
            with self.subTest(first):
                self.write("AGENTS.md", self.block("1.1.0").replace("- P-1. Do one thing.\n", f"- P-1. {first}\n- P-1. Do one thing.\n"))
                self.commit()
                self.assert_rejected("AGENTS.md P- lines do not match live spine")

    def test_withdrawing_a_purpose_statement_is_a_major_bump(self):
        for version, valid in (("2.0.0", True), ("1.0.1", False)):
            with self.subTest(version):
                self.git("reset", "-q", "--hard", self.base)
                self.write("docs/agents/spine.md", self.spine(version, "").replace("Do one thing.", "Do one thing. (withdrawn 2026-01-02)"))
                self.log_entry(version, "- Withdrew P-1: retired.\n")
                self.write("AGENTS.md", self.block(version).replace("- P-1. Do one thing.", "- None ratified yet."))
                self.commit()
                if valid:
                    result = self.validate()
                    self.assertEqual(result.returncode, 0, result.stderr)
                else:
                    self.assert_rejected("wrong version bump: expected 2.0.0")

    def test_plain_statement_ids_match_the_excerpt(self):
        # `- P-1. text` without bold is read as a statement, so the excerpt comparison must read it the same way.
        self.rebase_on(self.spine("1.0.0", "").replace("**", ""))
        self.write("docs/agents/spine.md", self.spine("1.1.0", "- A-2. New part.\n").replace("**", ""))
        self.log_entry("1.1.0", "- Added A-2: New part.\n")
        self.write("AGENTS.md", self.block("1.1.0"))
        self.commit()
        result = self.validate()
        self.assertEqual(result.returncode, 0, result.stderr)

    COMMENTED = "has statement lines inside an HTML comment; remove the comment"

    def test_leftover_template_comment_is_rejected_by_name(self):
        # Its example lines read as statements; the message names the cause, where "duplicate statement ID" did not.
        comment = re.search(r"<!--.*?-->\n", (VALIDATOR.parent / "spine.md").read_text(), re.S).group(0)
        self.assertIn("- **P-1.**", comment)
        self.write("docs/agents/spine.md", self.spine("1.1.0", "- **A-2.** New part.\n") + "\n" + comment)
        self.log_entry("1.1.0", "- Added A-2: New part.\n")
        self.write("AGENTS.md", self.block("1.1.0"))
        self.commit()
        self.assert_rejected("docs/agents/spine.md " + self.COMMENTED)
        # At ratification too: setup is where the comment gets left in.
        self.git("rm", "-rq", "--cached", ".")
        self.git("commit", "-qm", "empty", "--allow-empty")
        self.base = self.git("rev-parse", "HEAD").strip()
        self.write("docs/agents/spine.md", self.spine("1.0.0", "") + "\n" + comment)
        self.write("docs/agents/spine-log.md", "# Spine log\n\n## 2026-01-01 · 1.0.0 · ratified\n\n- Ratified.\n")
        self.write("AGENTS.md", self.block("1.0.0"))
        self.commit()
        self.assert_rejected("docs/agents/spine.md " + self.COMMENTED, "--pull-request")

    def test_comment_already_on_the_base_names_the_way_out(self):
        # The base cannot be read, so not even the amendment that removes the comment passes: say what does.
        self.rebase_on(self.spine("1.0.0", "") + "\n<!--\n- **A-7.** Draft.\n-->\n")
        self.regenerated(self.spine("1.0.1", ""))
        self.assert_rejected("docs/agents/spine.md has statement lines inside an HTML comment; it is on the base "
                             "branch, so an administrator must merge its removal without this check")

    def test_quoted_comment_markers_do_not_hide_statements(self):
        # Comment markers quoted inside statements are text: every statement between them is still read.
        quoted = lambda version, extra: self.spine(version, extra).replace("Core.", "Core `<!-- x`.").replace("Follow AGENTS.md.", "Follow `-->`.")
        self.rebase_on(quoted("1.0.0", "- **A-2.** Middle.\n"))
        self.write("docs/agents/spine.md", quoted("1.0.1", ""))
        self.log_entry("1.0.1", "- Regenerated AGENTS.md block.\n")
        self.write("AGENTS.md", self.block("1.0.1"))
        self.commit()
        self.assert_rejected("old statement IDs removed: A-2")

    def regenerated(self, spine):
        """A patch amendment whose log claims no statement change."""
        self.git("reset", "-q", "--hard", self.base)
        self.write("docs/agents/spine.md", spine)
        self.log_entry("1.0.1", "- Regenerated AGENTS.md block.\n")
        self.write("AGENTS.md", self.block("1.0.1"))
        self.commit()

    def test_comment_that_closes_mid_line_hides_nothing(self):
        # Markdown ends such a comment on its opening line: the text after it and the lines below are still shown.
        for name, spine, message in (
                ("closes at once", self.spine("1.0.1", "\n<!-->\n- **A-2.** Shown part.\n<!-- -->\n"), "new A-2 lacks log bullet"),
                ("closes with --!>", self.spine("1.0.1", "\n<!-- x --!>\n- **A-2.** Shown part.\n<!-- -->\n"), "new A-2 lacks log bullet"),
                ("new statement", self.spine("1.0.1", "<!-- note --> See also:\n- **A-2.** Hidden part.\n<!-- end -->\n"),
                 "new A-2 lacks log bullet"),
                ("retirement", self.spine("1.0.1", "").replace(
                    "Do one thing.\n", "Do one thing.\n<!-- x --> (withdrawn 2026-01-02)\n<!-- -->\n"),
                 "existing P-1 changed without a valid edit, withdrawal, or supersession")):
            with self.subTest(name):
                self.regenerated(spine)
                self.assert_rejected(message)

    def test_text_after_a_comment_does_not_hide_the_statements_below_it(self):
        noted = lambda version, extra: self.spine(version, extra).replace(
            "- **P-1.**", "<!-- owner: dana --> Reviewed quarterly.\n- **P-1.**").replace(
            "Stay small.\n", "Stay small.\n\n<!-- constraints end -->\n")
        self.rebase_on(noted("1.0.0", ""))
        self.write("docs/agents/spine.md", noted("1.1.0", "- **A-2.** New part.\n"))
        self.log_entry("1.1.0", "- Added A-2: New part.\n")
        self.write("AGENTS.md", self.block("1.1.0"))
        self.commit()
        result = self.validate()
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_comment_markers_inside_a_code_fence_hide_nothing(self):
        # Inside a fence Markdown shows `<!--` as text, so the statement between the two fences is live.
        self.regenerated(self.spine("1.0.1", "\n```\n<!--\n```\n- **A-2.** Hidden part.\n```\n-->\n```\n"))
        self.assert_rejected(self.COMMENTED)

    def test_trailing_spaces_and_an_empty_cell_do_not_block_a_row_retirement(self):
        new = "| V-2 | Sprocket | A part. | label | `sprocket/` |\n"
        empty = self.ROW.replace("`widget/` |\n", "|\n")
        for name, base_row, row, added, bullets in (
                ("spaces after the retired row", self.ROW, self.ROW.replace(" |\n", " (superseded by V-2 on 2026-01-02) |  \n"),
                 new, "- Superseded V-1 by V-2: renamed.\n"),
                ("spaces after the base row", self.ROW.replace(" |\n", " |  \n"), self.ROW.replace(" |\n", " | (withdrawn 2026-01-02)\n"),
                 "", "- Withdrew V-1: unused.\n"),
                ("empty last cell", empty, empty.replace("| |\n", "| (withdrawn 2026-01-02) |\n"), "", "- Withdrew V-1: unused.\n")):
            with self.subTest(name):
                self.git("reset", "-q", "--hard", self.start)
                self.rebase_on(self.vocabulary("1.0.0", self.ROWS.replace(self.ROW, base_row)))
                self.git("reset", "-q", "--hard", self.base)
                self.write("docs/agents/spine.md", self.vocabulary("1.1.0", self.ROWS.replace(self.ROW, row) + added))
                self.log_entry("1.1.0", bullets)
                self.write("AGENTS.md", self.block("1.1.0"))
                self.commit()
                result = self.validate()
                self.assertEqual(result.returncode, 0, result.stderr)

    def test_amend_skill_says_what_the_check_enforces(self):
        skill = (VALIDATOR.parents[1] / "skills/amend-spine/SKILL.md").read_text()
        self.assertNotIn("which statements to keep", skill)
        self.assertIn("every live `P` and `C` statement", skill)
        self.assertIn("inside the row's last cell", skill)

    def contract(self, *steps):
        rows = "".join(f"| `{step}` | the change has reached `{step}` | `In {step}` |\n" for step in steps)
        return ("# Tracker\n\n## Promotion path\n\n| Step | Reached when | This team's status |\n|---|---|---|\n"
                f"{rows}| release | a release record contains the change | `Done` |\n\n- Status driver: `action`\n")

    def set_base_contract(self, content):
        self.write("docs/agents/issue-tracker.md", content)
        self.commit()
        self.base = self.git("rev-parse", "HEAD").strip()

    def promotion(self):
        self.amend()
        self.write("other.txt", "unrelated")
        self.commit()

    def test_promotion_into_non_entry_base_skips(self):
        self.set_base_contract(self.contract("staging", "main"))
        self.promotion()
        self.assertNotEqual(self.validate("--pull-request").returncode, 0)
        result = self.validate("--pull-request", "--base-ref", "main")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.strip(), "skipped: base main is not the entry branch staging")

    def test_entry_base_still_validated(self):
        self.set_base_contract(self.contract("staging", "main"))
        self.promotion()
        result = self.validate("--pull-request", "--base-ref", "staging")
        self.assertNotEqual(result.returncode, 0)
        self.assertNotIn("skipped", result.stdout)

    def test_unbackticked_entry_cell_names_the_entry_branch(self):
        self.set_base_contract(self.contract("staging", "main").replace("`staging` |", "staging |", 1))
        self.promotion()
        result = self.validate("--pull-request", "--base-ref", "main")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.strip(), "skipped: base main is not the entry branch staging")

    def test_indented_table_and_fenced_example_read_as_the_action_does(self):
        text = self.contract("staging", "main").replace("| Step |", "```\n| `dev` | x | `In dev` |\n```\n\n| Step |", 1)
        text = "\n".join("  " + line if line.startswith("|") else line for line in text.splitlines()) + "\n"
        self.set_base_contract(text)
        self.promotion()
        result = self.validate("--pull-request", "--base-ref", "main")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.strip(), "skipped: base main is not the entry branch staging")

    def test_head_cannot_redefine_entry_branch(self):
        self.set_base_contract("# Tracker\n\nNo path section.\n")
        self.promotion()
        self.write("docs/agents/issue-tracker.md", self.contract("staging", "main"))
        self.commit()
        result = self.validate("--pull-request", "--base-ref", "main", "--default-branch", "main")
        self.assertNotEqual(result.returncode, 0)
        self.assertNotIn("skipped", result.stdout)

    def test_no_section_uses_default_branch(self):
        self.promotion()
        self.assertNotEqual(self.validate("--pull-request", "--base-ref", "main", "--default-branch", "main").returncode, 0)
        result = self.validate("--pull-request", "--base-ref", "other", "--default-branch", "main")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.strip(), "skipped: base other is not the entry branch main")

    def test_no_section_and_no_default_branch_fails_closed(self):
        self.promotion()
        result = self.validate("--pull-request", "--base-ref", "main")
        self.assertNotEqual(result.returncode, 0)
        self.assertNotIn("skipped", result.stdout)

    def test_first_row_that_is_not_a_branch_fails_closed(self):
        self.set_base_contract("# Tracker\n\n## Promotion path\n\n| Step | Reached when | This team's status |\n|---|---|---|\n"
                               "| release | a release record contains the change | `Done` |\n")
        self.promotion()
        result = self.validate("--pull-request", "--base-ref", "main", "--default-branch", "main")
        self.assertNotEqual(result.returncode, 0)
        self.assertNotIn("skipped", result.stdout)

    def test_queue_mode_skips_non_entry_base(self):
        self.set_base_contract(self.contract("staging", "main"))
        self.amend(version="1.0.0")
        self.assertNotEqual(self.validate("--queue").returncode, 0)
        result = self.validate("--queue", "--base-ref", "main")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("skipped", result.stdout)
        self.assertNotEqual(self.validate("--queue", "--base-ref", "staging").returncode, 0)

    def test_workflow_passes_base_ref(self):
        text = (VALIDATOR.parent / "spine-merge-queue.yml").read_text()
        self.assertIn("BASE_REF: ${{ github.base_ref }}", text)
        self.assertIn("BASE_REF: ${{ github.event.merge_group.base_ref }}", text)
        self.assertIn('"${BASE_REF#refs/heads/}"', text)
        self.assertIn("DEFAULT_BRANCH: ${{ github.event.repository.default_branch }}", text)
        self.assertEqual(text.count('--default-branch "$DEFAULT_BRANCH"'), 2)
        for line in text.splitlines():
            if line.strip().startswith("run:"):
                self.assertNotIn("${{", line)


if __name__ == "__main__":
    unittest.main()
