"""Checks for the GraphQL reference's copy rule and for how its installed copy is refreshed.

references/graphql.md is copied unchanged into a repository as docs/agents/linear-graphql.md.
scripts/known-graphql.txt lists the sha256 of every committed revision of the reference, so
an installed copy nobody edited can be told from one somebody did.
"""

import hashlib
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import contract_upgrade as cu  # noqa: E402

REFERENCE = ROOT / "references/graphql.md"
INSTALLED = "`docs/agents/linear-graphql.md`"
FIRST_REVISION = "4b4834c8a784dba5964780eec19f7b40ab01181c42e697b6c29b469ad013e50e"   # commit 5d6451f, 2026-08-24
POINTERS = ("skills/linear-tracking/SKILL.md", "skills/orient-spine/SKILL.md",
            "skills/setup-spine/SKILL.md", "references/target-repo.md")
PROSE = sorted(p for folder in ("skills", "references") for p in (ROOT / folder).rglob("*.md") if p != REFERENCE)
COMMAND = "python3 <plugin>/scripts/contract_upgrade.py graphql-copy docs/agents/linear-graphql.md"
STATES = ("`missing`", "`current`", "`older`", "`unrecognised`")
# Files that write, stage or refresh the installed copy, or say they leave it alone. Every other one reads recipes
# from the plugin's copy, so it has no reason to name the installed one.
WRITERS = {"skills/setup-linear-tracking/SKILL.md", "skills/setup-spine/SKILL.md", "skills/migrate-linear-tracking/SKILL.md",
           "skills/validate-linear-settings/SKILL.md", "references/migrate-retrofit.md", "references/migrate-superpowers.md"}
RULE = (
    "**Which copy to read.** The plugin ships this file as `graphql.md` in its `references` folder, and setup copies it "
    "unchanged into a repository as `docs/agents/linear-graphql.md`, a generated file. A session with the plugin reads the "
    "plugin's copy, in every repository it works on, a target repository included, even where a tracker contract names the "
    "installed copy; the installed copy is for a session without the plugin, and may be an earlier revision. Repository "
    "rules go in the tracker contract, never in the installed copy: migration replaces one nobody edited without asking, "
    "and asks before it replaces an edited one. Access restrictions stay each repository's own: read them from the contract "
    "of the repository the work is in.")


def read(path):
    return (ROOT / path).read_text()


def line_with(text, phrase):
    found = [line for line in text.splitlines() if phrase in line]
    assert len(found) == 1, (phrase, len(found))
    return found[0]


def digest(data):
    return hashlib.sha256(data).hexdigest()


class CopyRuleTest(unittest.TestCase):
    def test_the_reference_opens_with_the_copy_rule(self):
        self.assertEqual(REFERENCE.read_text().split("\n\n")[1], RULE)   # the one statement: a reword is a decision

    def test_the_four_older_statements_point_at_the_rule(self):
        for path in POINTERS:
            self.assertIn('"Which copy to read"', read(path), path)

    def test_only_the_files_that_write_the_installed_copy_name_it(self):
        naming = {p.relative_to(ROOT).as_posix() for p in PROSE if "linear-graphql.md" in p.read_text()}
        self.assertEqual(naming, WRITERS)
        self.assertIn("whichever file its contract names for recipes", read("skills/linear-tracking/SKILL.md"))
        for path in ("skills/linear-tracking/SKILL.md", "skills/orient-spine/SKILL.md", "references/target-repo.md"):
            self.assertNotIn("installed copy", read(path), path)
        self.assertIn(f"Copy this plugin's `references/graphql.md` to {INSTALLED} unchanged.",
                      read("skills/setup-linear-tracking/SKILL.md"))   # a changed copy would read as edited

    def test_no_skill_reads_recipes_from_the_installed_copy(self):
        for path in PROSE:
            text = path.read_text()
            for old in ("older copy lacks", "older copy may lack", "repo copy", "copy lacks", "stale copy", f"the target's {INSTALLED}",
                        f"per {INSTALLED}", f" in {INSTALLED}", f" of {INSTALLED}", f"An older {INSTALLED}",
                        f"an older {INSTALLED}"):
                self.assertNotIn(old, text, path.relative_to(ROOT))

    def test_the_reference_cites_plugin_files_as_the_plugins(self):
        text = REFERENCE.read_text()   # a session without the plugin reads this file where those paths do not exist
        for path in ("references/", "skills/", "templates/", "docs/guide.md", "docs/research"):
            self.assertNotIn(path, text)
        self.assertIn("the plugin's template `status_action.py`", text)
        for name in ("cross-repo.md", "migrate-retrofit.md", "folder-projects.md", "settings-validation.md"):
            self.assertIn(f"the plugin's reference `{name}`", text)
        self.assertIn('the plugin\'s guide, "Linear OAuth app"', text)
        self.assertIn("the plugin's research note of 2026-10-30", text)


class RefreshTest(unittest.TestCase):
    def test_setup_spine_refreshes_the_whole_file_or_leaves_it(self):
        step = read("skills/setup-spine/SKILL.md").split("### 5. ")[1].split("### 6. ")[0]
        self.assertNotIn("append the `## Spine` section", step)
        rule = line_with(step, "graphql-copy")
        for phrase in ("scripts/contract_upgrade.py graphql-copy", *STATES, "leave the file", "tell your human partner",
                       "When the command cannot run", "Change the file whole or not at all."):
            self.assertIn(phrase, rule)
        for verb in ("append", "insert", "add "):
            self.assertNotIn(verb, rule)

    def test_retrofit_asks_only_about_a_copy_it_does_not_recognise(self):
        retrofit = read("references/migrate-retrofit.md")
        rule = line_with(retrofit, "graphql-copy")
        for phrase in (COMMAND, *STATES, "no gate line", "never overwrite it without a yes",
                       "If the command prints no word, treat the file as `unrecognised`"):
            self.assertIn(phrase, rule)
        self.assertNotIn("if missing", line_with(read("references/migrate-superpowers.md"), INSTALLED))
        for old in ("diff -q", "pre-project recipes"):
            self.assertNotIn(old, retrofit)

    def test_the_migration_gate_flags_only_an_unrecognised_copy(self):
        skill = read("skills/migrate-linear-tracking/SKILL.md")
        flagged = line_with(skill, "**Flagged items, each its own gate line**")
        self.assertTrue(flagged.endswith(f"overwriting a {INSTALLED} that `graphql-copy` reports `unrecognised`."), flagged[-120:])
        self.assertNotIn("`older`", flagged)
        self.assertNotIn("differs from the plugin copy", skill)
        inventory = skill.split("## 2. Inventory")[1].split("## 3. Confirm")[0]
        every_lane = line_with(inventory, "**GraphQL reference copy, every lane.**")   # the edits lane merges nothing
        for phrase in ("graphql-copy", "retrofit reference's Merge rules", "Whatever the lanes"):
            self.assertIn(phrase, every_lane)
        write = line_with(skill, "**Write the go-forward config.**")
        self.assertIn("is missing or `older`", write)

    def test_the_record_step_is_documented(self):
        self.assertIn("After editing `references/graphql.md`, run `python3 scripts/contract_upgrade.py record-graphql` "
                      "and commit `scripts/known-graphql.txt`; the test suite fails when the current file is missing "
                      "from the list.", read("AGENTS.md"))
        guide = read("docs/guide.md")
        for name in ("`scripts/known-graphql.txt`", "`graphql-copy`", "`record-graphql`"):
            self.assertIn(name, guide)

    def test_the_acceptance_list_has_scenario_43(self):
        last = next(line for line in read("tests/README.md").splitlines() if line.startswith("43. "))
        for phrase in ("graphql-copy", "`older`", "`unrecognised`", "no gate line"):
            self.assertIn(phrase, last)


class ListTest(unittest.TestCase):
    @unittest.skipUnless(subprocess.run(["git", "rev-parse", "--is-shallow-repository"], cwd=ROOT, capture_output=True,
                                        text=True).stdout.strip() == "false", "needs the reference's full git history")
    def test_history_records_every_committed_revision(self):
        with tempfile.TemporaryDirectory() as tmp:
            copy = pathlib.Path(tmp) / "known.txt"
            self.assertGreaterEqual(cu.record_graphql(copy, history=True), 23)
            lines = copy.read_text().splitlines()
        self.assertEqual(lines[0], FIRST_REVISION)
        self.assertEqual(lines[-1], digest(REFERENCE.read_bytes()))

    def test_the_current_reference_is_listed(self):
        self.assertIn(digest(REFERENCE.read_bytes()), cu.GRAPHQL_KNOWN.read_text().split(),
                      "run `python3 scripts/contract_upgrade.py record-graphql`")

    def test_the_list_holds_every_revision_once(self):
        lines = cu.GRAPHQL_KNOWN.read_text().splitlines()
        self.assertTrue(all(re.fullmatch(r"[0-9a-f]{64}", line) for line in lines))
        self.assertEqual(len(lines), len(set(lines)))
        self.assertGreaterEqual(len(lines), 23)   # the reference's committed revisions at 0.13.2
        self.assertIn(FIRST_REVISION, lines)

    def test_record_graphql_is_safe_to_rerun(self):
        with tempfile.TemporaryDirectory() as tmp:
            copy = pathlib.Path(tmp, "known.txt")
            copy.write_bytes(cu.GRAPHQL_KNOWN.read_bytes())
            self.assertEqual(cu.record_graphql(copy), 0)
            self.assertEqual(copy.read_bytes(), cu.GRAPHQL_KNOWN.read_bytes())
            empty = pathlib.Path(tmp, "empty.txt")
            self.assertEqual(cu.record_graphql(empty), 1)
            self.assertEqual(empty.read_text(), digest(REFERENCE.read_bytes()) + "\n")


class CopyStateTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = pathlib.Path(tmp.name)
        self.reference = self.dir / "graphql.md"
        self.older = b"# Recipes\n\nan older revision\n" + b"query { viewer { id } }\n" * 4000
        self.reference.write_bytes(self.older + b"a recipe added since\n")
        self.known = self.dir / "known.txt"
        self.known.write_text(digest(self.older) + "\n" + digest(self.reference.read_bytes()) + "\n")
        self.installed = self.dir / "linear-graphql.md"

    def state(self):
        return cu.copy_state(self.installed, self.reference, self.known)

    def test_no_file_is_missing(self):
        self.assertEqual(self.state(), "missing")

    def test_the_plugins_text_is_current(self):
        self.installed.write_bytes(self.reference.read_bytes())
        self.assertEqual(self.state(), "current")

    def test_an_earlier_revision_is_older(self):
        self.installed.write_bytes(self.older)
        self.assertEqual(self.state(), "older")

    def test_an_edited_copy_is_unrecognised(self):
        for text in (self.older + b"\nOur rule: ask before any write.\n", self.older[:-1],
                     self.reference.read_bytes() + b"\n## Spine\n", b""):
            self.installed.write_bytes(text)
            self.assertEqual(self.state(), "unrecognised", text[-40:])

    def test_a_link_is_unrecognised_wherever_it_points(self):   # a copy would write through it, outside the repository
        target = self.dir / "elsewhere.md"
        self.installed.symlink_to(target)
        self.assertEqual(self.state(), "unrecognised")
        target.write_bytes(self.older)
        self.assertEqual(self.state(), "unrecognised")


class CommandTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.plugin = pathlib.Path(tmp.name, "plugin")
        for name in ("scripts", "references", "templates"):
            shutil.copytree(ROOT / name, self.plugin / name, ignore=shutil.ignore_patterns("__pycache__"))
        self.installed = pathlib.Path(tmp.name, "repo/docs/agents/linear-graphql.md")
        self.installed.parent.mkdir(parents=True)

    def run_copy(self):
        return subprocess.run([sys.executable, str(self.plugin / "scripts/contract_upgrade.py"), "graphql-copy",
                               str(self.installed)], capture_output=True, text=True)

    def test_it_prints_the_state_and_writes_nothing(self):
        older = b"# Linear GraphQL Recipes\n\nAn earlier revision.\n"
        with (self.plugin / "scripts/known-graphql.txt").open("a") as out:
            out.write(digest(older) + "\n")
        self.assertEqual((self.run_copy().stdout, self.installed.exists()), ("missing\n", False))
        for data, state in ((REFERENCE.read_bytes(), "current"), (older, "older"), (older + b"\nA local rule.\n", "unrecognised")):
            self.installed.write_bytes(data)
            result = self.run_copy()
            self.assertEqual((result.returncode, result.stdout, result.stderr), (0, state + "\n", ""))
            self.assertEqual(self.installed.read_bytes(), data)

    def test_a_missing_list_is_an_error(self):
        (self.plugin / "scripts/known-graphql.txt").unlink()
        self.installed.write_bytes(REFERENCE.read_bytes())
        result = self.run_copy()
        self.assertEqual((result.returncode, result.stdout), (2, ""))
        self.assertEqual(len(result.stderr.strip().splitlines()), 1, result.stderr)
        self.assertIn("known-graphql.txt", result.stderr)
        self.assertNotIn(str(self.installed), result.stderr)   # the list is what is wrong, not the copy

    def test_a_copy_that_cannot_be_read_is_an_error(self):
        self.installed.mkdir()
        result = self.run_copy()
        self.assertEqual((result.returncode, result.stdout), (2, ""))
        self.assertEqual(len(result.stderr.strip().splitlines()), 1, result.stderr)


if __name__ == "__main__":
    unittest.main()
