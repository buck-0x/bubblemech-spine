"""Checks for the contract upgrade route.

The files under tests/fixtures/contracts/ are tracker contracts rendered from
templates/issue-tracker.linear.md at released revisions (RENDERED) with VALUES. They are
checked in because a CI checkout may be shallow. Never reformat them: the tests compare
them block by block.
"""

import collections, inspect, json   # beside the existing imports
import importlib.util
import os
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "templates"))

import status_action as sa  # noqa: E402

FIXTURE_DIR = ROOT / "tests/fixtures/contracts"
RENDERED = {"0.1.0": "56221d6", "0.6.0": "7a1ca00", "0.7.0": "f33f81f",
            "0.8.0": "73897a1", "0.9.0": "69ec8e5", "0.10.0": "3f21863"}
VALUES = {"TEAM_KEY": "ENG", "TEAM_ID": "team-uuid", "PROJECT_NAME": "Example",
          "PROJECT_ID": "project-uuid", "PROJECT_SHARED": "no", "EXTRA_PROJECTS": "none",
          "GITHUB_INTEGRATION": "true", "TEAM_PROPERTY": "linear-team",
          "PROJECT_PROPERTY": "none", "RELEASE_TRACKING": "off", "DEFAULT_BRANCH": "main",
          "API_KEY_VARIABLE": "LINEAR_API_KEY"}


def fill(text):
    return re.sub(r"\{\{([A-Z_]+)\}\}", lambda m: VALUES[m[1]], text)


def fixture(version):
    return (FIXTURE_DIR / f"{version}.md").read_text()


sys.path.insert(0, str(ROOT / "scripts"))
import contract_upgrade as cu  # noqa: E402

TEMPLATE = ROOT / "templates/issue-tracker.linear.md"
SPINE = ROOT / "templates/spine-section.linear.md"
WAYFINDING = ROOT / "templates/wayfinding-section.linear.md"
SCRIPT = ROOT / "scripts/contract_upgrade.py"
CURRENT = fill(TEMPLATE.read_text())   # the contract a fresh setup writes today


def reference_text():
    return (ROOT / "references/contract-upgrade.md").read_text()


def run(*args):
    return subprocess.run([sys.executable, str(SCRIPT), *args], capture_output=True, text=True)


class FixtureTest(unittest.TestCase):
    def test_the_rendered_contracts_are_checked_in(self):
        self.assertEqual(sorted(p.stem for p in FIXTURE_DIR.glob("*.md")), sorted([*RENDERED, "0.10.0-local-status-flow"]))
        for version in RENDERED:
            self.assertNotIn("{{", fixture(version), version)

    def test_each_parses_to_a_one_row_path(self):
        for version in RENDERED:
            text = fixture(version)
            contract = sa.parse_contract(text, "trunk")
            self.assertEqual(len(contract.steps), 1, version)
            self.assertEqual(contract.entry_branch, "main" if "## Promotion path" in text else "trunk", version)

    def test_the_spine_validator_reads_the_same_entry_branch(self):
        spec = importlib.util.spec_from_file_location("validate_spine", ROOT / "templates/validate-spine.py")
        validator = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(validator)
        self.addCleanup(os.chdir, os.getcwd())
        for version in RENDERED:
            with tempfile.TemporaryDirectory() as repo:
                target = pathlib.Path(repo, "docs/agents/issue-tracker.md")
                target.parent.mkdir(parents=True)
                target.write_text(fixture(version))
                for args in (["init", "-q"], ["add", "-A"],
                             ["-c", "user.email=t@example.com", "-c", "user.name=T",
                              "-c", "commit.gpgsign=false", "commit", "-qm", "fixture"]):
                    subprocess.check_call(["git", *args], cwd=repo)
                os.chdir(repo)
                # A contract with the section names its first row; one without falls back to the default.
                expected = "main" if "## Promotion path" in fixture(version) else "trunk"
                self.assertEqual(validator.entry_branch("HEAD", "trunk"), expected, version)
                os.chdir(ROOT)


class LifecycleSkillTest(unittest.TestCase):
    def test_the_to_spec_guard_names_no_version(self):
        skill = (ROOT / "skills/linear-tracking/SKILL.md").read_text()
        self.assertNotIn("0.6.0 and earlier", skill)
        self.assertIn("a contract without it defines no to-spec parents", skill)
        self.assertIn("Whatever the contract's version", skill)


def sections_of(path):
    return cu.parse(pathlib.Path(path).read_text())


def section(sections, name):
    return next(s for s in sections if s.name == name)


class SplitterTest(unittest.TestCase):
    def test_raw_text_round_trips(self):
        texts = [p.read_text() for p in (TEMPLATE, SPINE, WAYFINDING)] + [fixture(v) for v in RENDERED]
        texts += ["", "no final newline", "a\r\n\r\n- b\r\n  c\r\n", fixture("0.10.0").replace("\n", "\r\n")]
        for text in texts:
            self.assertEqual("".join(s.raw for s in cu.parse(text)), text)

    def test_section_names(self):
        self.assertEqual([s.name for s in sections_of(TEMPLATE)], [
            "(intro)", "Where issues live", "How to talk to Linear", "Triage labels",
            "Referencing and reading issues", "Publishing specs (to-spec)",
            "Publishing tickets (to-tickets)", "Working conventions (every session)",
            "Promotion path", "Completion scope and release stages", "PR review",
            "Recording deviations", "Retiring specs and plans", "If this file is not enough"])
        scope = section(sections_of(TEMPLATE), "Completion scope and release stages")
        self.assertEqual([s.name for s in scope.items if isinstance(s, cu.Section)], [
            "Stage mapping", "Entry evidence", "Closure route", "Feature pattern",
            "Team settings while release tracking is on"])

    def test_a_fence_opens_no_section_and_no_block(self):   # Review Focus 1
        path = section(sections_of(TEMPLATE), "Promotion path")
        blocks = [b for b in path.items if isinstance(b, cu.Block)]
        self.assertEqual([b.label for b in blocks if b.kind == "item"],
                         ["Status driver", "Also merged on this team", "Role statuses", "Secret store"])
        self.assertEqual(sum(b.kind == "code" for b in blocks), 1)

    def test_an_indented_fence_opens_no_section_and_no_block(self):
        cases = {"## A\n\nPara text.\n\n  ```\n## Inside\n- x\n  ```\n": ["Para text.\n", "  ```\n## Inside\n- x\n  ```\n"],
                 "## A\n\nPara text\n  ```\n  a\n\n## Inside\n  ```\n": ["Para text\n  ```\n  a\n\n## Inside\n  ```\n"]}
        for text, blocks in cases.items():
            sections = cu.parse(text)
            self.assertEqual("".join(s.raw for s in sections), text)
            self.assertEqual([s.name for s in sections], ["(intro)", "A"])
            self.assertEqual([(b.kind, b.text) for _, b in cu.walk(sections)], [("para", t) for t in blocks])

    def test_an_item_travels_with_its_nested_items(self):
        amend = next(b for _, b in cu.walk(sections_of(SPINE)) if b.label == "Amend only at events")
        for lead in ("**Spec approval.**", "**Plan retirement.**", "**Human request.**"):
            self.assertIn(lead, amend.text)

    def test_only_a_list_item_has_a_label(self):
        path = section(sections_of(TEMPLATE), "Promotion path")
        bold = next(b for b in path.items if isinstance(b, cu.Block) and b.text.startswith("**Status driver** is"))
        self.assertEqual((bold.kind, bold.label), ("para", None))
        self.assertEqual(cu.name_of(bold), '"**Status driver** is `linear` (the team\'s"')
        retiring = section(sections_of(TEMPLATE), "Retiring specs and plans")
        delete = next(b for b in retiring.items if isinstance(b, cu.Block) and b.text.startswith("5. Delete"))
        self.assertEqual(cu.name_of(delete), '"Delete the spec file and the"')
        bullet = cu.parse("## S\n\n- an unlabelled bullet with seven words here\n")[1].items[0]
        self.assertEqual(cu.name_of(bullet), '"an unlabelled bullet with seven words"')
        markers = [b.label for _, b in cu.walk(sections_of(TEMPLATE)) if b.kind == "marker"]
        self.assertEqual(markers, ["WAYFINDING-SECTION", "SPINE-SECTION", "COORDINATION-SECTION"])

    def test_a_label_names_one_block_in_a_section(self):   # decision 37
        for path in (TEMPLATE, SPINE, WAYFINDING):
            seen = collections.Counter((name, b.label) for name, b in cu.walk(sections_of(path)) if b.label)
            self.assertEqual([key for key, n in seen.items() if n > 1], [], path)


class NormaliserTest(unittest.TestCase):
    def test_layout_compares_equal(self):   # Review Focus 2
        base = "- **Status flow:** one two three\n  four five\n"
        for variant in (base.replace("\n", "\r\n"), "* **Status flow:** one two three four five\n",
                        "- **Status flow:** one   two\n  three four\n  five   \n"):
            self.assertEqual(cu.normalise(variant), cu.normalise(base))
        self.assertEqual(cu.normalise("3. step\n"), cu.normalise("7) step\n"))
        self.assertEqual(cu.normalise("| a | b |\n|---|:---:|\n| 1 | 2 |\n"),
                         cu.normalise("|a|b|\n| ----- | ----- |\n|1|2|\n"))
        self.assertEqual(cu.wording_hash(base), cu.wording_hash(base.replace("\n", "\r\n")))

    def test_quotes_and_escapes_are_a_difference(self):
        self.assertNotEqual(cu.normalise('say "yes"'), cu.normalise("say “yes”"))
        self.assertNotEqual(cu.normalise("a_b"), cu.normalise("a\\_b"))


class MapTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.map = cu.load_map()
        cls.template = cu.template_sections()                       # section templates in place of the markers
        cls.plain = cu.parse(cu.Templates.current().contract)       # the markers themselves

    def test_row_kinds(self):
        kinds = collections.Counter(r.kind for r in self.map.rows)
        self.assertEqual(dict(kinds), {"feature set": 6, "decline literal": 3, "value line": 17,
                                       "configured block": 3, "absence is valid": 4, "never rewrite": 3,
                                       "flagged": 1, "runtime guard": 9})

    def test_set_names_literals_and_members(self):
        self.assertEqual({s.name: s.literal for s in self.map.sets}, {
            "promotion path text": "SYNC-TODO: promotion path not configured",
            "completion scope text": "SYNC-TODO: completion scope section not installed",
            "to-spec binding": "SYNC-TODO: to-spec binding not installed",
            "target repository text": "SYNC-TODO: target repository text not installed",
            "folder project text": "SYNC-TODO: folder project text not installed",
            "cross-repository text": "SYNC-TODO: cross-repository text not installed"})
        sets = {s.name: s for s in self.map.sets}
        self.assertEqual((len(sets["promotion path text"].members), len(sets["promotion path text"].exempt)), (16, 3))
        self.assertEqual(len(sets["cross-repository text"].members), 19)
        self.assertEqual(len(sets["cross-repository text"].vocabulary), 20)
        self.assertEqual(sets["promotion path text"].vocabulary, ("entry branch", "entry step"))
        self.assertEqual(sets["folder project text"].vocabulary, ("**Which project a new item goes to.**",))
        for name in ("completion scope text", "to-spec binding", "target repository text"):
            self.assertEqual(sets[name].vocabulary, ())

    def test_decline_literal_rows(self):
        rows = {(r.section, r.block): (r.literal, r.phrase) for r in self.map.rows if r.kind == "decline literal"}
        self.assertEqual(rows, {
            ("PR review", ""): ("SYNC-TODO: PR review contract guidance not upgraded", ""),
            ("Working conventions (every session)", "Status flow"):
                ("SYNC-TODO: status flow repair sentence not installed", "Status repaired to"),
            ("Spine", "Amend only at events"):
                ("SYNC-TODO: spine merge-gate guidance not upgraded", "only on GitHub Enterprise")})

    def test_a_decline_phrase_is_in_its_template_block(self):
        rows = [r for r in self.map.rows if r.kind == "decline literal" and r.phrase]
        self.assertEqual(len(rows), 2)
        for row in rows:   # a template that drops the phrase would offer its own wording to nobody
            unit = cu.find(self.template, f"{row.section} / {row.block}" if row.block else f"## {row.section}")
            self.assertIn(row.phrase, " ".join(unit.raw.split()), f"{row.section} / {row.block}")

    def test_value_line_rows(self):
        lines = collections.Counter(r.section for r in self.map.rows if r.kind == "value line")
        self.assertEqual(dict(lines), {"Where issues live": 7, "Promotion path": 5,
                                       "Completion scope and release stages": 1,
                                       "Completion scope and release stages > Stage mapping": 3, "Spine": 1})
        self.assertTrue(self.map.is_value_line("Spine", "Claim staleness window"))
        self.assertTrue(self.map.is_value_line("Where issues live", "Also works issues from"))
        self.assertFalse(self.map.is_value_line("Working conventions (every session)", "Status flow"))

    def test_every_row_names_something_the_templates_have(self):   # the spec's check 1
        for row in self.map.rows:
            if row.kind in ("decline literal", "value line", "configured block", "absence is valid"):
                name = f"{row.section} / {row.block}" if row.block else f"## {row.section}"
                if row.block == "Release record":
                    self.assertIn("- Release record:", section(self.template, "Promotion path").raw)
                else:
                    self.assertIsNotNone(cu.find(self.template, name) or cu.find(self.plain, name), name)
        for s in self.map.sets:
            for name in s.members + s.exempt:
                self.assertIsNotNone(cu.find(self.template, name), f"{s.name}: {name}")

    def test_vocabulary_is_covered(self):   # the spec's check 2
        for s in self.map.sets:
            listed = {id(cu.find(self.template, name)) for name in s.members + s.exempt}
            for where, block in cu.walk(self.template):
                if s.section and where.split(" > ")[0] == s.section:
                    continue
                text = cu.normalise(block.text).lower()
                if any(cu.normalise(term).lower() in text for term in s.vocabulary):
                    self.assertIn(id(block), listed, f"{s.name}: {where} / {cu.name_of(block)}")

    def test_machine_read_labels_have_rows(self):   # the spec's check 3
        source = "".join(inspect.getsource(f) for f in (sa.parse_contract, sa._shared, sa._path_steps, sa._roles))
        read = set(re.findall(r'(?:\.get\(|_id_pair\(\w+, |bullets\[)"([A-Z][A-Za-z ]+)"', source))
        self.assertEqual(len(read), 11)
        marked = {r.block for r in self.map.rows if r.kind == "value line" and r.note.startswith("machine-read")}
        self.assertEqual(read, marked)
        tables = [r for r in self.map.rows if r.kind == "configured block" and r.note.startswith("machine-read")]
        self.assertEqual(sorted(r.section for r in tables),
                         ["Completion scope and release stages > Stage mapping", "Promotion path"])

    def test_guard_phrases_are_in_the_lifecycle_skill(self):   # decision 20
        skill = (ROOT / "skills/linear-tracking/SKILL.md").read_text()
        for row in self.map.rows:
            if row.kind == "runtime guard":
                self.assertEqual(skill.count(row.phrase), 1, row.phrase)

    def test_cross_repository_clauses_name_their_blocks(self):
        table = (ROOT / "references/cross-repo.md").read_text().split("## The edit set's clauses")[1]
        cells = re.findall(r"(?m)^\| (\d+) \| `([^`]+)` \|", table)
        self.assertEqual([int(n) for n, _ in cells], list(range(1, 21)))
        members = set(next(s for s in self.map.sets if s.name == "cross-repository text").members)
        for _, name in cells:
            self.assertIn(name, members)
            self.assertIsNotNone(cu.find(self.template, name), name)

    def test_hand_rolled_spine_insertions_are_listed(self):   # decision 38
        body = reference_text().split("## A hand-rolled Spine section")[1].split("\n## ")[0]
        for phrase in ("only on GitHub Enterprise", "for this repository",
                       "leaves a member ticket's file list and its SPINE-TODO lines alone"):
            self.assertIn(phrase, body)

    def test_a_row_that_names_nothing_fails_to_load(self):
        with tempfile.TemporaryDirectory() as tmp:
            broken = pathlib.Path(tmp, "map.md")
            text = reference_text()
            self.assertIn("| Status flow |", text)
            broken.write_text(text.replace("| Status flow |", "| Status flo |", 1))
            with self.assertRaises(cu.MapError):
                cu.load_map(broken)

    def test_a_member_list_that_cannot_be_read_fails_to_load(self):
        text = reference_text()
        head = "### target repository text\n"
        start = text.index(head)
        body = text[start:text.index("\n### ", start + 1)]
        first = "- `(intro) / \"Issues for this repo live in Linear\"`"
        second = "- `How to talk to Linear / \"Neither, or Linear unreachable mid-task\"`"
        self.assertIn("Members:\n", body)
        self.assertIn("\n" + first, body)
        self.assertIn("\n" + second, body)
        for changed in (body.replace("Members:\n", "Members\n"), body.replace("\n" + first, "\n  " + first),
                        body.replace("\n" + second, "\n\nSome note.\n\n" + second),   # the list cut short
                        body.replace("\n" + second, "\n  " + second)):                 # a continuation line
            with self.subTest(changed=changed[:200]), tempfile.TemporaryDirectory() as tmp:
                broken = pathlib.Path(tmp, "map.md")
                broken.write_text(text.replace(body, changed))
                with self.assertRaisesRegex(cu.MapError, "target repository text"):
                    cu.load_map(broken)


class KnownWordingsTest(unittest.TestCase):
    def listed(self, text):
        known, upgrade_map = cu.load_known(), cu.load_map()
        return [(where, cu.name_of(b)) for where, b in cu.walk(cu.parse(text))
                if not upgrade_map.is_value_line(where, b.label) and cu.wording_hash(b.text) not in known]

    def test_every_current_block_is_listed(self):
        for path in (TEMPLATE, SPINE, WAYFINDING):
            self.assertEqual(self.listed(path.read_text()), [], path)

    def test_every_fixture_block_is_listed(self):
        # A fixture is an old template with values filled; only blocks that carried a value differ.
        for version, rev in RENDERED.items():
            unknown = self.listed(fixture(version))
            self.assertEqual([n for n in unknown if n != ("Promotion path", '"| Step | Reached when |"')], [], version)

    def test_the_list_is_flat_and_has_no_repeats(self):
        lines = cu.KNOWN.read_text().splitlines()
        self.assertTrue(all(re.fullmatch(r"[0-9a-f]{64}", line) for line in lines))
        self.assertEqual(len(lines), len(set(lines)))

    def test_record_wordings_is_safe_to_rerun(self):
        with tempfile.TemporaryDirectory() as tmp:
            copy = pathlib.Path(tmp, "known.txt")
            copy.write_bytes(cu.KNOWN.read_bytes())
            self.assertEqual(cu.record_wordings(copy), 0)
            self.assertEqual(copy.read_bytes(), cu.KNOWN.read_bytes())
            empty = pathlib.Path(tmp, "empty.txt")
            empty.write_text("")
            self.assertGreater(cu.record_wordings(empty), 100)

    def test_a_list_without_a_final_newline_stays_whole(self):
        with tempfile.TemporaryDirectory() as tmp:
            copy = pathlib.Path(tmp, "known.txt")
            copy.write_text("\n".join(cu.KNOWN.read_text().splitlines()[:-1]))
            self.assertEqual(cu.record_wordings(copy), 1)
            text = copy.read_text()
            self.assertTrue(all(re.fullmatch(r"[0-9a-f]{64}", line) for line in text.splitlines()))
            self.assertTrue(text.endswith("\n"))
            self.assertEqual(cu.load_known(copy), cu.load_known())

    def test_agents_file_names_the_command(self):
        self.assertIn("After editing a template, run `python3 scripts/contract_upgrade.py record-wordings` and commit "
                      "`scripts/known-wordings.txt`; the test suite fails when a current block is missing from the list.",
                      (ROOT / "AGENTS.md").read_text())


def by_block(found):
    return {(d.section, d.block): d for d in found}


COORDINATION_LINE = next((l for l in CURRENT.splitlines() if l.startswith("<!-- COORDINATION-SECTION")), "")
COORDINATION = """## Coordination

- Max workers: `4`
- Lease script: `scripts/agent-lease.sh`

### Shared resources

| Name | Guards | Take before | Hold until | TTL | Max |
|---|---|---|---|---|---|
"""


def with_sections(text, spine=None, wayfinding=None):
    """Put a section where its marker is, as setup-spine and the wayfinding setup do."""
    for marker, body in (("<!-- SPINE-SECTION", spine), ("<!-- WAYFINDING-SECTION", wayfinding)):
        if body is not None:
            text = re.sub(rf"(?m)^{re.escape(marker)}.*\n", lambda m: body, text, count=1)
    return text


class DifferTest(unittest.TestCase):
    def test_the_current_template_has_no_differences(self):
        self.assertEqual(cu.differences(CURRENT), [])
        both = with_sections(CURRENT, SPINE.read_text(), WAYFINDING.read_text())
        self.assertEqual(cu.differences(both), [])
        self.assertEqual(cu.differences(both.replace("\n", "\r\n")), [])

    def test_a_rendered_fixture_holds_only_known_wordings(self):
        found = cu.differences(fixture("0.10.0"))
        self.assertTrue(found)
        self.assertFalse([d.block for d in found if d.wording == "unknown"])
        new = by_block(found)[("Publishing tickets (to-tickets)", "Tickets that land in another repository")]
        self.assertEqual((new.kind, new.wording, new.installed, new.removed), ("absent", None, None, 0))
        self.assertEqual(new.rows, ["set: cross-repository text"])
        self.assertEqual(len([d for d in found if d.template is not None]), 22)   # 18 set members, the three markers, the API key rung
        flow = by_block(found)[("Working conventions (every session)", "Status flow")]
        self.assertEqual((flow.kind, flow.wording), ("differs", "known"))
        self.assertTrue({"set: promotion path text", "set: completion scope text", "set: cross-repository text",
                         "literal: SYNC-TODO: status flow repair sentence not installed"} <= set(flow.rows))
        self.assertEqual(flow.lacks, ["under a cross-repository parent a PR names its own issue and nothing else"])

    def test_an_absent_section_is_one_unit(self):
        found = cu.differences(fixture("0.1.0"))
        scope = [d for d in found if d.section.startswith("Completion scope and release stages")]
        self.assertEqual([(d.block, d.kind) for d in scope], [(None, "absent")])
        self.assertTrue(scope[0].template.startswith("## Completion scope and release stages\n"))
        self.assertIn("### Closure route", scope[0].template)
        self.assertTrue({"set: completion scope text", "set: cross-repository text"} <= set(scope[0].rows))
        path = [d for d in found if d.section == "Promotion path"]
        self.assertEqual([(d.block, d.kind) for d in path], [(None, "absent")])
        self.assertIn("absence is valid", path[0].rows)

    def test_value_lines_and_configured_blocks_are_present_or_absent(self):
        found = cu.differences(fixture("0.7.0"))
        absent = {d.block for d in found if "value line" in d.rows}
        self.assertEqual(absent, {"Shared with other repositories", "Also works issues from", "Repository property",
                                  "API key variable"})
        self.assertTrue(all(d.kind == "absent" and d.template is None for d in found if "value line" in d.rows))
        renamed = fixture("0.10.0").replace("- Team: `ENG`", "- Team: `OPS`")
        renamed = renamed.replace("| `main` | the change has reached `main` |", "| `trunk` | the change has reached `trunk` |", 1)   # the fenced example holds the same row
        self.assertEqual(renamed.count("`OPS`") + renamed.count("`trunk`"), 3)
        self.assertEqual([d.id for d in cu.differences(renamed)], [d.id for d in cu.differences(fixture("0.10.0"))])

    def test_configured_items_are_left_out_of_pairing(self):   # decision 7; Review Focus 4
        text = CURRENT.replace("- (no overrides)\n", "- `needs-info`: `waiting`\n- Ask before closing.\n")
        self.assertEqual(cu.differences(text), [])

    def test_a_local_wording_is_shown_and_a_local_addition_is_not(self):   # Review Focus 4
        added = CURRENT.replace("- **Trust Linear, not memory", "- **House rule:** ask Dana first.\n- **Trust Linear, not memory", 1)
        self.assertNotEqual(added, CURRENT)
        self.assertEqual(cu.differences(added), [])
        edited = CURRENT.replace("**Repo links outlive branches:**", "**Repo links outlive branches:** Ask first.", 1)
        (only,) = cu.differences(edited)
        self.assertEqual((only.block, only.kind, only.wording), ("Repo links outlive branches", "differs", "unknown"))
        self.assertIn("Ask first.", only.installed)
        self.assertEqual(only.rows, ["set: promotion path text"])

    def test_labelled_blocks_pair_whatever_their_order(self):   # decisions 7 and 9
        work = section(cu.parse(CURRENT), "Working conventions (every session)")
        first, second = [b for b in work.items if isinstance(b, cu.Block)][:2]
        swapped = CURRENT.replace(first.raw + second.raw, second.raw + first.raw)
        self.assertNotEqual(swapped, CURRENT)
        self.assertEqual(cu.differences(swapped), [])

    def test_an_unlabelled_block_pairs_by_similarity(self):   # decision 7
        current = cu.Templates.current()
        opening = "Spec and plan files live in the repo only while their work is in flight"
        reworded = current.contract.replace(opening, "Spec and plan files stay in the repo only while their work is in flight", 1)
        (only,) = cu.differences(CURRENT, templates=cu.Templates(reworded, current.spine, current.wayfinding))
        self.assertEqual((only.section, only.kind, only.wording), ("Retiring specs and plans", "differs", "known"))
        self.assertEqual((only.added, only.removed), (1, 1))

    def test_a_dropped_block_and_a_replaced_run(self):
        current = cu.Templates.current()
        bullet = next(b for _, b in cu.walk(cu.parse(current.contract)) if b.label == "Trust Linear, not memory")
        without = cu.Templates(current.contract.replace(bullet.raw, ""), current.spine, current.wayfinding)
        (dropped,) = cu.differences(CURRENT, templates=without)
        self.assertEqual((dropped.kind, dropped.wording, dropped.template), ("dropped", "known", None))
        swapped = cu.Templates(current.contract.replace(bullet.raw, "- Entirely different words about nothing shared here.\n"),
                               current.spine, current.wayfinding)
        (run_,) = cu.differences(CURRENT, templates=swapped)
        self.assertEqual(run_.kind, "replaced-run")
        self.assertIn("Trust Linear, not memory", run_.installed)

    def test_nothing_inside_a_hand_rolled_section_is_proposed(self):   # decisions 3 and 38
        text = with_sections(fixture("0.10.0"),
                             spine="## Spine\n\nOur own spine rules.\n\n- **Amend only at events** by asking Dana.\n\n",
                             wayfinding="## Wayfinding operations\n\nOurs.\n\n### The map\n\n- One issue.\n\n")
        found = cu.differences(text)
        self.assertFalse([d for d in found if d.section.split(" > ")[0] in ("Spine", "Wayfinding operations")])
        self.assertFalse([d for d in found if d.block in ("SPINE-SECTION", "WAYFINDING-SECTION")])

    def test_a_repository_s_own_staleness_window_is_not_a_difference(self):
        own = SPINE.read_text().replace("72 hours", "48 hours")
        self.assertNotEqual(own, SPINE.read_text())
        self.assertEqual(cu.differences(with_sections(CURRENT, spine=own)), [])
        bullet = next(line + "\n" for line in SPINE.read_text().splitlines() if "Claim staleness window" in line)
        without = with_sections(CURRENT, spine=SPINE.read_text().replace(bullet, ""))
        (only,) = cu.differences(without)
        self.assertEqual((only.section, only.block, only.kind, only.template, only.rows),
                         ("Spine", "Claim staleness window", "absent", None, ["value line"]))
        left = cu.apply_ids(without, [only.id])   # the agent writes the bullet from the section template
        self.assertEqual((left.written, left.agent, left.text), ([], [only.id], without))

    def test_a_template_origin_section_is_compared_by_block(self):
        before_rename = SPINE.read_text().replace("(bubblemech-spine plugin)", "(linear-tracking plugin)")
        self.assertNotEqual(before_rename, SPINE.read_text())
        (only,) = cu.differences(with_sections(CURRENT, spine=before_rename))
        self.assertEqual((only.section, only.block, only.kind, only.wording),
                         ("Spine", "Read it via orientation", "differs", "known"))

    def test_markers(self):
        bare = re.sub(r"(?m)^<!-- (SPINE|WAYFINDING)-SECTION.*\n\n", "", CURRENT)
        self.assertEqual([(d.block, d.kind) for d in cu.differences(bare)], [("SPINE-SECTION", "absent")])
        marker = {text: next(line for line in text.splitlines() if line.startswith("<!-- SPINE-SECTION"))
                  for text in (CURRENT, fixture("0.10.0"))}
        old = CURRENT.replace(marker[CURRENT], marker[fixture("0.10.0")])
        self.assertNotEqual(old, CURRENT)
        self.assertEqual([(d.block, d.kind, d.wording) for d in cu.differences(old)], [("SPINE-SECTION", "differs", "known")])

    def test_the_marker_follows_the_spine_marker(self):
        markers = re.findall(r"(?m)^<!-- ([A-Z-]+-SECTION):", TEMPLATE.read_text())
        self.assertEqual(markers, ["WAYFINDING-SECTION", "SPINE-SECTION", "COORDINATION-SECTION"])

    def test_the_coordination_marker(self):
        line = COORDINATION_LINE
        self.assertTrue(line)
        bare = CURRENT.replace(line + "\n\n", "")
        self.assertEqual([(d.block, d.kind) for d in cu.differences(bare)], [("COORDINATION-SECTION", "absent")])
        self.assertEqual(cu.differences(CURRENT.replace(line + "\n", COORDINATION)), [])   # the section stands for the marker
        self.assertEqual(cu.differences(CURRENT.replace(line, line + "\n\n" + COORDINATION)), [])   # marker and section
        reworded = CURRENT.replace(line, "<!-- COORDINATION-SECTION: our own words. -->")
        self.assertEqual([(d.block, d.kind, d.wording) for d in cu.differences(reworded)],
                         [("COORDINATION-SECTION", "differs", "unknown")])

    def test_lacks_reads_through_hard_wrapping(self):   # Review Focus 2
        key = ("Working conventions (every session)", "Status flow")
        self.assertIn("Status repaired to", by_block(cu.differences(fixture("0.8.0")))[key].lacks)
        base = by_block(cu.differences(fixture("0.10.0")))[key]
        wrapped = fixture("0.10.0").replace(base.installed, base.installed.replace("Status repaired to", "Status repaired\n  to"))
        self.assertNotEqual(wrapped, fixture("0.10.0"))
        flow = by_block(cu.differences(wrapped))[key]
        self.assertEqual(flow.wording, "known")
        self.assertNotIn("Status repaired to", flow.lacks)

    def test_an_id_follows_both_texts(self):
        found = cu.differences(fixture("0.10.0"))
        ids = [d.id for d in found]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertTrue(all(re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*-[0-9a-f]{4,}", i) for i in ids))
        flow = by_block(found)[("Working conventions (every session)", "Status flow")]
        self.assertTrue(flow.id.startswith("wc-status-flow-"))
        self.assertEqual(flow.id, by_block(cu.differences(fixture("0.10.0")))[("Working conventions (every session)", "Status flow")].id)
        edited = fixture("0.10.0").replace(flow.installed, flow.installed.replace(" the ", " that ", 1))
        self.assertNotIn(flow.id, [d.id for d in cu.differences(edited)])

    def test_an_absent_subsection_names_its_sets(self):
        def without(name):
            return re.sub(rf"(?ms)^### {re.escape(name)}\n.*?(?=^##)", "", CURRENT, count=1)

        (closure,) = cu.differences(without("Closure route"))
        self.assertEqual((closure.section, closure.block, closure.kind),
                         ("Completion scope and release stages > Closure route", None, "absent"))
        self.assertTrue(closure.template.startswith("### Closure route\n"))
        self.assertTrue({"set: cross-repository text", "set: promotion path text"} <= set(closure.rows))
        (mapping,) = cu.differences(without("Stage mapping"))
        self.assertEqual((mapping.section, mapping.block), ("Completion scope and release stages > Stage mapping", None))
        self.assertFalse([r for r in mapping.rows if r.startswith("set: ")])   # the map lists no member there

    def test_identical_differences_get_distinct_ids(self):
        current = cu.Templates.current()
        para = next(b for _, b in cu.walk(cu.parse(current.contract)) if b.text.startswith("Order matters:"))
        without = cu.Templates(current.contract.replace(para.raw, ""), current.spine, current.wayfinding)
        (single,) = cu.differences(CURRENT, templates=without)
        twice = cu.differences(CURRENT.replace(para.raw, para.raw * 2, 1), templates=without)
        self.assertEqual([d.kind for d in twice], ["dropped", "dropped"])
        ids = [d.id for d in twice]
        self.assertNotEqual(ids[0], ids[1])
        self.assertTrue(all(re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*-[0-9a-f]{4,}", i) for i in ids))
        self.assertEqual(ids[0], single.id)

    def test_a_later_block_of_one_label_is_a_local_addition(self):   # decision 37
        current = cu.Templates.current()
        bullet = next(b for _, b in cu.walk(cu.parse(current.contract)) if b.label == "Trust Linear, not memory")
        without = cu.Templates(current.contract.replace(bullet.raw, ""), current.spine, current.wayfinding)
        (single,) = cu.differences(CURRENT, templates=without)
        twice = cu.differences(CURRENT.replace(bullet.raw, bullet.raw * 2, 1), templates=without)
        self.assertEqual([(d.kind, d.id) for d in twice], [("dropped", single.id)])

    def test_a_local_line_before_a_template_label_keeps_the_real_block(self):   # decision 37; final review 1
        real = next(b for _, b in cu.walk(cu.parse(fixture("0.10.0"))) if b.label == "Status flow")
        note = "- **Status flow:** In our team, also ping Dana in Slack before moving anything to Done.\n"
        text = fixture("0.10.0").replace(real.raw, note + real.raw, 1)
        found = cu.differences(text)
        self.assertFalse([d for d in found if d.kind in ("dropped", "replaced-run") and real.text in d.installed])
        out = cu.apply_ids(text, [d.id for d in found if d.wording != "unknown"]).text
        self.assertIn(real.text, out)
        self.assertIn(note, out)


class CliDiffTest(unittest.TestCase):
    def test_diff_prints_json_and_writes_nothing(self):
        with tempfile.TemporaryDirectory() as tmp:
            contract = pathlib.Path(tmp, "issue-tracker.md")
            contract.write_text(fixture("0.9.0"))
            result = run("diff", str(contract))
            self.assertEqual(result.returncode, 0, result.stderr)
            objects = json.loads(result.stdout)
            self.assertEqual(set(objects[0]), {"id", "section", "block", "kind", "wording", "rows",
                                               "added", "removed", "installed", "template", "lacks"})
            self.assertEqual(contract.read_text(), fixture("0.9.0"))

    def test_diff_refuses_what_is_not_a_contract(self):
        with tempfile.TemporaryDirectory() as tmp:
            other = pathlib.Path(tmp, "notes.md")
            other.write_text("# Notes\n\nNothing like a tracker contract.\n")
            for target in (other, pathlib.Path(tmp, "missing.md")):
                result = run("diff", str(target))
                self.assertEqual((result.returncode, result.stdout), (2, ""))
                self.assertTrue(result.stderr.strip())


def proposals(text):
    """What migration proposes by default: everything but a section whose absence is valid."""
    return [d for d in cu.differences(text) if not (d.block is None and "absence is valid" in d.rows)]


class ApplyTest(unittest.TestCase):
    def test_no_ids_is_byte_identical(self):   # the spec's check 6
        for version in RENDERED:
            for text in (fixture(version), fixture(version).replace("\n", "\r\n"), fixture(version).rstrip("\n")):
                self.assertEqual(cu.apply_ids(text, []).text, text)

    def test_the_round_trip_reaches_the_current_template(self):   # the spec's checks 4 and 5
        upgrade_map = cu.load_map()
        for version in RENDERED:
            installed = fixture(version)
            applied = cu.apply_ids(installed, [d.id for d in proposals(installed)])
            text = fill(applied.text)
            self.assertEqual([d for d in proposals(text) if d.template is not None], [], version)
            self.assertNotIn("\n\n\n", text, version)
            for where, block in cu.walk(cu.parse(installed)):
                if upgrade_map.is_value_line(where, block.label):
                    self.assertIn(block.text, text, f"{version}: {block.label}")
            contract = sa.parse_contract(text, "main")
            self.assertEqual((len(contract.steps), contract.entry_branch), (1, "main"), version)

    def test_the_round_trip_keeps_one_marker_and_every_label(self):   # final review 2
        template = cu.template_sections()
        spine = SPINE.read_text().replace("(bubblemech-spine plugin)", "(linear-tracking plugin)")
        wayfinding = WAYFINDING.read_text()
        for version in RENDERED:
            for name, installed in (("bare", fixture(version)),
                                    ("sections", with_sections(fixture(version), spine, wayfinding))):
                if name == "sections" and "<!-- SPINE-SECTION" not in fixture(version):
                    installed = installed.replace("## If this file is not enough", spine + "## If this file is not enough", 1)
                with self.subTest(version=version, contract=name):
                    text = fill(cu.apply_ids(installed, [d.id for d in proposals(installed)]).text)
                    names = {s.name for s in cu.parse(text)}
                    for marker, section_name in cu.SECTION_MARKERS.items():
                        count = text.count("<!-- " + marker)
                        self.assertLessEqual(count, 1, marker)
                        self.assertFalse(count and section_name in names, marker)
                    labels = {(where, b.label) for where, b in cu.walk(cu.parse(text)) if b.label}
                    installed_paths = {where for where, _ in cu.walk(cu.parse(text))}
                    upgrade_map = cu.load_map()
                    for where, b in cu.walk(template):
                        if b.label and b.kind != "marker" and where in installed_paths \
                                and not upgrade_map.is_value_line(where, b.label):
                            self.assertIn((where, b.label), labels)

    def test_applying_the_marker_puts_it_after_the_spine_marker(self):
        self.assertTrue(COORDINATION_LINE)
        bare = CURRENT.replace(COORDINATION_LINE + "\n\n", "")
        (only,) = cu.differences(bare)
        out = cu.apply_ids(bare, [only.id]).text
        self.assertEqual(re.findall(r"(?m)^<!-- ([A-Z-]+-SECTION):", out),
                         ["WAYFINDING-SECTION", "SPINE-SECTION", "COORDINATION-SECTION"])
        self.assertEqual(out, CURRENT)
        self.assertEqual(cu.differences(out), [])

    def test_an_absent_marker_lands_after_the_installed_section_before_it(self):   # issue 49
        spine, wayfinding = SPINE.read_text(), WAYFINDING.read_text()
        for name, whole, line in (
                ("spine installed", with_sections(CURRENT, spine=spine), COORDINATION_LINE),
                ("both installed", with_sections(CURRENT, spine, wayfinding), COORDINATION_LINE),
                ("wayfinding installed", with_sections(CURRENT, wayfinding=wayfinding),
                 next(l for l in CURRENT.splitlines() if l.startswith("<!-- SPINE-SECTION")))):
            with self.subTest(name):
                bare = whole.replace(line + "\n\n", "")
                self.assertNotEqual(bare, whole)
                (only,) = cu.differences(bare)
                out = cu.apply_ids(bare, [only.id]).text
                self.assertEqual(out, whole)
                self.assertEqual(cu.differences(out), [])

    def test_a_section_kept_earlier_in_the_file_does_not_draw_the_marker(self):   # issue 49
        spine_line = next(l for l in CURRENT.splitlines() if l.startswith("<!-- SPINE-SECTION"))
        early = CURRENT.replace(spine_line + "\n\n", "").replace(
            "## Triage labels", "## Spine\n\nOur own spine notes.\n\n## Triage labels", 1)
        bare = early.replace(COORDINATION_LINE + "\n\n", "")
        self.assertNotEqual(bare, early)
        (only,) = cu.differences(bare)
        out = cu.apply_ids(bare, [only.id]).text
        self.assertEqual(out, early)   # after the Wayfinding marker, inside its own section
        self.assertEqual(cu.differences(out), [])

    def test_a_missing_last_subsection_lands_before_the_markers_after_it(self):   # issue 49
        whole = with_sections(CURRENT, wayfinding=WAYFINDING.read_text())
        last = "### " + WAYFINDING.read_text().split("\n### ")[-1]
        bare = whole.replace(last + "\n", "")
        self.assertNotEqual(bare, whole)
        (only,) = cu.differences(bare)
        out = cu.apply_ids(bare, [only.id]).text
        self.assertEqual(out, whole)
        self.assertEqual(cu.differences(out), [])

    def test_no_template_tree_inside_coordination(self):   # issue 49
        with self.assertRaisesRegex(ValueError, "Coordination"):
            cu._tree(cu.Templates.current(), "Coordination")
        for name in cu.SECTION_MARKERS.values():
            if name != "Coordination":
                self.assertTrue(cu._tree(cu.Templates.current(), name))

    def test_applying_leaves_an_installed_coordination_section_alone(self):
        for version in RENDERED:
            with self.subTest(version):
                installed = fixture(version).replace("## If this file is not enough",
                                                     COORDINATION + "\n## If this file is not enough", 1)
                self.assertIn(COORDINATION, installed)
                found = proposals(installed)
                self.assertTrue(found)
                out = cu.apply_ids(installed, [d.id for d in found]).text
                self.assertNotIn("<!-- COORDINATION-SECTION", out)
                raw = [section(cu.parse(text), "Coordination").raw for text in (installed, out)]
                self.assertEqual(raw[0], raw[1])

    def test_a_template_origin_spine_is_compared_when_the_marker_section_is_absent(self):   # final review 2
        spine = SPINE.read_text().replace("(bubblemech-spine plugin)", "(linear-tracking plugin)")
        text = fixture("0.1.0").replace("## If this file is not enough", spine + "## If this file is not enough", 1)
        self.assertNotIn("## Retiring specs and plans", text)
        self.assertIn(("Spine", "Read it via orientation"), {(d.section, d.block) for d in cu.differences(text)})

    def test_unapproved_blocks_stay_byte_for_byte(self):
        installed = fixture("0.8.0")
        one = by_block(cu.differences(installed))[("Working conventions (every session)", "Repo links outlive branches")]
        applied = cu.apply_ids(installed, [one.id])
        self.assertEqual(applied.written, [one.id])
        before = [b.raw for _, b in cu.walk(cu.parse(installed)) if b.label != "Repo links outlive branches"]
        after = [b.raw for _, b in cu.walk(cu.parse(applied.text)) if b.label != "Repo links outlive branches"]
        self.assertEqual(before, after)
        self.assertIn(one.template, applied.text)

    def test_an_absent_section_lands_where_the_template_has_it(self):
        installed = fixture("0.6.0")
        spec = next(d for d in cu.differences(installed) if d.section == "Publishing specs (to-spec)" and d.block is None)
        names = [s.name for s in cu.parse(cu.apply_ids(installed, [spec.id]).text)]
        self.assertEqual(names[names.index("Publishing specs (to-spec)") + 1], "Publishing tickets (to-tickets)")

    def test_a_written_section_reports_its_placeholders(self):   # Review Focus 3
        installed = fixture("0.1.0")
        scope = next(d for d in cu.differences(installed) if d.section == "Completion scope and release stages")
        applied = cu.apply_ids(installed, [scope.id])
        self.assertEqual(applied.placeholders, ["RELEASE_TRACKING"])
        value = next(d for d in cu.differences(fixture("0.7.0")) if d.block == "Repository property")
        left = cu.apply_ids(fixture("0.7.0"), [value.id])
        self.assertEqual((left.written, left.agent, left.text), ([], [value.id], fixture("0.7.0")))

    def test_a_changed_text_refuses(self):   # Review Focus 5
        installed = fixture("0.10.0")
        found = by_block(cu.differences(installed))
        flow = found[("Working conventions (every session)", "Status flow")]
        other = found[("Working conventions (every session)", "Completion")]
        edited = installed.replace(flow.installed, flow.installed.replace(" the ", " that ", 1))
        with self.assertRaises(cu.StaleIds) as caught:
            cu.apply_ids(edited, [other.id, flow.id, "nope-0000"])
        self.assertEqual(caught.exception.ids, [flow.id, "nope-0000"])

    def test_a_second_run_refuses(self):   # Review Focus 5
        with tempfile.TemporaryDirectory() as tmp:
            contract = pathlib.Path(tmp, "issue-tracker.md")
            contract.write_text(fixture("0.9.0"))
            ids = [d["id"] for d in json.loads(run("diff", str(contract)).stdout) if d["template"]][:3]
            first = run("apply", str(contract), "--ids", *ids)
            self.assertEqual((first.returncode, json.loads(first.stdout)["written"]), (0, ids))
            written = contract.read_bytes()
            second = run("apply", str(contract), "--ids", ",".join(ids))
            self.assertEqual(second.returncode, 3)
            for stale in ids:
                self.assertIn(stale, second.stderr)
            self.assertEqual(contract.read_bytes(), written)
            self.assertEqual(run("apply", str(contract), "--ids").returncode, 0)
            self.assertEqual(contract.read_bytes(), written)

    def test_ids_in_one_argument_split_on_spaces(self):   # final review 6
        with tempfile.TemporaryDirectory() as tmp:
            contract = pathlib.Path(tmp, "issue-tracker.md")
            contract.write_text(fixture("0.9.0"))
            ids = [d["id"] for d in json.loads(run("diff", str(contract)).stdout) if d["template"]][:3]
            result = run("apply", str(contract), "--ids", " ".join(ids))
            self.assertEqual((result.returncode, json.loads(result.stdout)["written"]), (0, ids), result.stderr)

    def test_apply_replaces_the_file_and_keeps_its_mode(self):   # final review 7
        with tempfile.TemporaryDirectory() as tmp:
            contract = pathlib.Path(tmp, "issue-tracker.md")
            contract.write_text(fixture("0.9.0"))
            os.chmod(contract, 0o640)
            link = pathlib.Path(tmp, "link.md")
            link.symlink_to(contract)
            ids = [d.id for d in cu.differences(fixture("0.9.0")) if d.template][:3]
            result = run("apply", str(link), "--ids", *ids)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertTrue(link.is_symlink())
            self.assertEqual(contract.read_bytes(), cu.apply_ids(fixture("0.9.0"), ids).text.encode("utf-8"))
            self.assertEqual(contract.stat().st_mode & 0o7777, 0o640)
            self.assertEqual(sorted(os.listdir(tmp)), ["issue-tracker.md", "link.md"])

    def test_a_failed_write_leaves_the_contract(self):   # final review 7
        with tempfile.TemporaryDirectory() as tmp:
            folder = pathlib.Path(tmp, "agents")
            folder.mkdir()
            contract = folder / "issue-tracker.md"
            contract.write_text(fixture("0.9.0"))
            ids = [d.id for d in cu.differences(fixture("0.9.0")) if d.template][:3]
            for path, mode in ((folder, 0o555), (contract, 0o444)):
                os.chmod(path, mode)
                try:
                    result = run("apply", str(contract), "--ids", *ids)
                finally:
                    os.chmod(path, 0o755 if path == folder else 0o644)
                self.assertEqual((result.returncode, result.stdout), (2, ""), path)
                self.assertEqual(len(result.stderr.strip().splitlines()), 1, result.stderr)
                self.assertEqual(contract.read_text(), fixture("0.9.0"))
                self.assertEqual(os.listdir(folder), ["issue-tracker.md"])

    def test_a_missing_wordings_list_is_an_error(self):   # final review 5
        with tempfile.TemporaryDirectory() as tmp:
            for name in ("scripts", "references", "templates"):
                shutil.copytree(ROOT / name, pathlib.Path(tmp, name), ignore=shutil.ignore_patterns("__pycache__"))
            pathlib.Path(tmp, "scripts/known-wordings.txt").unlink()
            contract = pathlib.Path(tmp, "issue-tracker.md")
            contract.write_text(fixture("0.9.0"))
            for args in (("diff", str(contract)), ("apply", str(contract), "--ids")):
                result = subprocess.run([sys.executable, str(pathlib.Path(tmp, "scripts/contract_upgrade.py")), *args],
                                        capture_output=True, text=True)
                self.assertEqual((result.returncode, result.stdout), (2, ""), args)
                self.assertEqual(len(result.stderr.strip().splitlines()), 1, result.stderr)
                self.assertIn("known-wordings.txt", result.stderr)
            self.assertEqual(contract.read_text(), fixture("0.9.0"))

    def test_a_run_breaks_at_a_section_marker(self):   # final review 8
        current = cu.Templates.current()
        blocks = [b for b in section(cu.parse(current.contract), "Retiring specs and plans").items
                  if isinstance(b, cu.Block)]
        way = next(b for b in blocks if b.label == "WAYFINDING-SECTION")
        each = blocks[blocks.index(way) - 1]
        self.assertTrue(each.text.startswith("Each row holds"))
        p1 = "Retired specs are listed in the ledger, one row each, newest last.\n\n"
        p2 = "The ledger is the only index of retired specs kept in the repository.\n\n"
        newer = "<!-- WAYFINDING-SECTION: newer marker words. -->\n"
        templates = cu.Templates(current.contract.replace(each.raw, "Pancakes and weather share nothing.\n\n", 1)
                                 .replace(way.text, newer, 1), current.spine, current.wayfinding)
        known = cu.load_known() | {cu.wording_hash(p1), cu.wording_hash(p2)}
        installed = CURRENT.replace(each.raw, p1, 1).replace(way.raw, way.raw + p2, 1)
        found = cu.differences(installed, templates=templates, known=known)
        self.assertFalse([d for d in found if d.kind == "replaced-run" and p2 in d.installed])
        out = cu.apply_ids(installed, [d.id for d in found], templates=templates, known=known).text
        self.assertEqual(out.count("<!-- WAYFINDING-SECTION"), 1)
        self.assertIn(newer, out)
        self.assertEqual(cu.differences(out, templates=templates, known=known), [])

    def test_overlapping_edits_are_refused(self):   # final review 8
        found = [cu.Difference(i, "S", None, "differs", "known", [], 0, 0, "", "", []) for i in ("a-0000", "b-0000")]
        cu._disjoint([(0, 10, 1, 0, "x"), (10, 10, 0, 1, "y")], found)   # touching is not overlapping
        with self.assertRaisesRegex(cu.Overlap, "a-0000.*b-0000"):
            cu._disjoint([(5, 20, 1, 1, "y"), (0, 10, 1, 0, "x")], found)

    def test_a_local_addition_beside_a_changed_block(self):   # Review Focus 4; final review 17
        installed = fixture("0.10.0")
        flow = by_block(cu.differences(installed))[("Working conventions (every session)", "Status flow")]
        self.assertEqual((flow.kind, flow.wording), ("differs", "known"))
        note = "- Ping the release channel when a status is repaired.\n"
        for text in (installed.replace(flow.installed, note + flow.installed, 1),
                     installed.replace(flow.installed, flow.installed + note, 1)):
            found = cu.differences(text)
            self.assertFalse([d for d in found if (d.installed and note in d.installed) or d.kind == "dropped"])
            self.assertEqual(by_block(found)[("Working conventions (every session)", "Status flow")].installed,
                             flow.installed)
            self.assertIn(note, cu.apply_ids(text, [d.id for d in found if d.wording != "unknown"]).text)

    def test_a_later_copy_of_a_label_is_never_proposed(self):   # decision 37
        blocks = {b.label: b for _, b in cu.walk(cu.parse(CURRENT))}
        flow, needs = blocks["Status flow"], blocks["Needs Human"]
        twice = CURRENT.replace(needs.raw, needs.raw + flow.raw, 1)
        self.assertNotEqual(twice, CURRENT)
        self.assertEqual(cu.differences(twice), [])

    def test_a_block_after_the_last_one_gets_its_blank_line(self):   # fix round 1, finding 2
        path = section(cu.parse(CURRENT), "Promotion path")
        anchor = [b for b in path.items if isinstance(b, cu.Block)][-2]
        cut = CURRENT[:CURRENT.index(anchor.text) + len(anchor.text)]
        for text in (cut, cut.rstrip("\n"), cut.replace("\n", "\r\n")):
            merged = next(d for d in cu.differences(text) if d.section == "Promotion path" and d.kind == "absent"
                          and d.block.startswith('"**Merged**'))
            out = cu.apply_ids(text, [merged.id]).text
            left = [d for d in cu.differences(out) if d.section == "Promotion path"]
            self.assertEqual(left, [], repr(text[-20:]))
            self.assertNotIn("\n\n\n", out.replace("\r\n", "\n"))
            self.assertEqual(out.endswith("\n"), text.endswith("\n"))
            if "\r\n" in text:
                self.assertIsNone(re.search(r"(?<!\r)\n", out))

    def test_a_section_at_the_end_of_the_file_gets_its_blank_line(self):   # fix round 1, finding 2
        text = CURRENT[:CURRENT.index("## If this file is not enough")].rstrip("\n") + "\n"
        (last,) = [d for d in cu.differences(text) if d.section == "If this file is not enough"]
        out = cu.apply_ids(text, [last.id]).text
        self.assertIn("-->\n\n## If this file is not enough\n", out)
        self.assertFalse(out.endswith("\n\n"))
        crlf = text.replace("\n", "\r\n")
        (last,) = [d for d in cu.differences(crlf) if d.section == "If this file is not enough"]
        self.assertIsNone(re.search(r"(?<!\r)\n", cu.apply_ids(crlf, [last.id]).text))

    def assert_all_absent_written(self, text):
        """Apply every absent unit; return the output after checking it holds them all, spaced."""
        before = cu.differences(text)
        absent = [d for d in before if d.kind == "absent" and d.template is not None]
        out = cu.apply_ids(text, [d.id for d in absent]).text
        after = cu.differences(out)
        self.assertFalse({(d.section, d.block) for d in absent} & {(d.section, d.block) for d in after if d.kind == "absent"})
        self.assertLessEqual({(d.section, d.block) for d in after if d.kind == "differs"},
                             {(d.section, d.block) for d in before if d.kind == "differs"})
        lf = out.replace("\r\n", "\n")
        self.assertNotIn("\n\n\n", lf)
        if lf.endswith("\n\n"):
            self.assertTrue(text.replace("\r\n", "\n").endswith("\n\n"))
        if "\r\n" in text:
            self.assertIsNone(re.search(r"(?<!\r)\n", out))
        return out

    def endings(self, blank):
        """A text ending in a blank line, in one newline, in none, and the first in CRLF."""
        self.assertTrue(blank.endswith("\n\n") and not blank.endswith("\n\n\n"))
        bare = blank.rstrip("\n")
        return {"blank": blank, "newline": bare + "\n", "none": bare, "crlf": blank.replace("\n", "\r\n")}

    def test_several_blocks_at_the_end_of_the_file(self):   # fix round 2
        path = section(cu.parse(CURRENT), "Promotion path")
        anchor = [b for b in path.items if isinstance(b, cu.Block)][-3]
        cut = CURRENT[:CURRENT.index(anchor.raw) + len(anchor.raw)]
        for name, text in self.endings(cut).items():
            with self.subTest(name):
                self.assert_all_absent_written(text)

    def test_several_sections_at_the_end_of_the_file(self):   # fix round 2
        cut = CURRENT[:CURRENT.index("## Retiring specs and plans")]
        for name, text in self.endings(cut).items():
            with self.subTest(name):
                out = self.assert_all_absent_written(text).replace("\r\n", "\n")
                self.assertIn("```\n\n## Retiring specs and plans\n", out)
                self.assertIn("-->\n\n## If this file is not enough\n", out)
                if name == "newline":
                    self.assertEqual(out, CURRENT)

    def test_several_blocks_at_one_point_in_the_middle(self):   # fix round 2
        blocks = {cu.name_of(b): b for _, b in cu.walk(cu.parse(CURRENT))}
        paragraphs = [b for b in section(cu.parse(CURRENT), "Promotion path").items if isinstance(b, cu.Block)][-2:]
        bullets = [blocks["Repo links outlive branches"], blocks["Trust Linear, not memory"]]
        for pair in (paragraphs, bullets):
            text = CURRENT.replace(pair[0].raw + pair[1].raw, "", 1)
            self.assertNotEqual(text, CURRENT)
            found = cu.differences(text)
            self.assertEqual(len(found), 2)
            self.assertEqual(cu.apply_ids(text, [d.id for d in found]).text, CURRENT)

    def test_a_bullet_joins_a_tight_list_tightly(self):   # fix round 1, finding 2
        installed = fixture("0.6.0")
        links = by_block(cu.differences(installed))[("Working conventions (every session)", "Repo links outlive branches")]
        out = cu.apply_ids(installed, [links.id]).text
        self.assertIn("\n" + links.template + "- ", out)
        self.assertNotIn("\n\n" + links.template, out)


def set_ids(found, upgrade_map, name):
    """The ids one set's approval covers."""
    own = next(s.section for s in upgrade_map.sets if s.name == name)
    return [d.id for d in found if f"set: {name}" in d.rows and d.wording != "unknown"
            and (d.block is not None or d.section == own)]


class SetTest(unittest.TestCase):
    def test_an_approved_set_leaves_a_local_member(self):   # decisions 32 and 33
        installed = fixture("0.10.0-local-status-flow")
        found = cu.differences(installed)
        members = [d for d in found if "set: cross-repository text" in d.rows]
        local = [d for d in members if d.wording == "unknown"]
        self.assertEqual([d.block for d in local], ["Status flow"])
        self.assertEqual(local[0].lacks, ["under a cross-repository parent a PR names its own issue and nothing else"])
        ids = set_ids(found, cu.load_map(), "cross-repository text")
        self.assertEqual(len(ids), len(members) - 1)
        applied = cu.apply_ids(installed, ids)
        self.assertIn(local[0].installed, applied.text)
        self.assertIn("**Tickets that land in another repository.**", applied.text)
        still = [d for d in cu.differences(applied.text) if "set: cross-repository text" in d.rows]
        self.assertEqual([(d.block, d.wording) for d in still if d.section != "Promotion path"], [("Status flow", "unknown")])

    def test_cross_repository_members_inside_an_absent_section(self):   # decisions 17 and 33
        found = cu.differences(fixture("0.6.0"))
        absent = {d.section: d.rows for d in found if d.block is None}
        self.assertIn("set: cross-repository text", absent["Publishing specs (to-spec)"])
        self.assertIn("set: to-spec binding", absent["Publishing specs (to-spec)"])
        self.assertTrue({"absence is valid", "set: promotion path text", "set: cross-repository text"} <= set(absent["Promotion path"]))
        self.assertFalse([d for d in found if d.block == "Finding and reading a spec parent"])
        to_spec = next(d for d in found if d.section == "Publishing specs (to-spec)")
        self.assertNotIn(to_spec.id, set_ids(found, cu.load_map(), "cross-repository text"))
        self.assertIn(to_spec.id, set_ids(found, cu.load_map(), "to-spec binding"))

    def test_a_set_is_installed_when_no_member_is_absent(self):
        def absent_members(version):
            return [d.block for d in cu.differences(fixture(version))
                    if "set: folder project text" in d.rows and d.kind == "absent"]
        self.assertEqual(absent_members("0.10.0"), [])
        self.assertIn("Stale-copy check", absent_members("0.8.0"))


MIGRATE = ROOT / "skills/migrate-linear-tracking/SKILL.md"
RETROFIT = ROOT / "references/migrate-retrofit.md"
CONTRACT_TEXT_LITERALS = [
    "SYNC-TODO: target repository text not installed", "SYNC-TODO: folder project text not installed",
    "SYNC-TODO: completion scope section not installed", "SYNC-TODO: to-spec binding not installed",
    "SYNC-TODO: PR review contract guidance not upgraded", "SYNC-TODO: status flow repair sentence not installed",
    "SYNC-TODO: promotion path not configured", "SYNC-TODO: spine merge-gate guidance not upgraded"]


def part(text, start, end):
    return text[text.index(start):text.index(end)]


class MigrationSkillTest(unittest.TestCase):
    def setUp(self):
        self.skill = MIGRATE.read_text()
        self.inventory = part(self.skill, "## 2. Inventory", "## 3. Confirm")
        self.confirm = part(self.skill, "## 3. Confirm", "## 4. Execute")
        self.execute = part(self.skill, "## 4. Execute", "## 5. Report")
        self.report = part(self.skill, "## 5. Report", "## Common Mistakes")
        self.retrofit = RETROFIT.read_text()

    def test_inventory_runs_diff_and_execute_runs_apply(self):
        self.assertIn("python3 <plugin>/scripts/contract_upgrade.py diff docs/agents/issue-tracker.md", self.inventory)
        self.assertIn("python3 <plugin>/scripts/contract_upgrade.py apply docs/agents/issue-tracker.md --ids", self.execute)
        self.assertNotIn("clause by clause", self.skill)
        self.assertIn("return to Confirm", self.execute)

    def test_missing_interpreter_is_reported(self):
        self.assertEqual(self.skill.count("SYNC-TODO: contract text not compared (python3 3.10 or later not found)"), 1)
        self.assertIn("never fall back to comparing by eye", self.inventory)

    def test_confirm_points_at_the_map(self):
        self.assertIn("references/contract-upgrade.md", self.confirm)
        for literal in CONTRACT_TEXT_LITERALS[:-1]:
            self.assertNotIn(literal, self.skill, literal)
        self.assertEqual(self.skill.count(CONTRACT_TEXT_LITERALS[-1]), 1)   # the hand-rolled Spine lane keeps its own
        self.assertNotIn(CONTRACT_TEXT_LITERALS[-1], self.confirm)
        for literal in ("SYNC-TODO: status Action not installed", "SYNC-TODO: status Action files not refreshed"):
            self.assertEqual(self.confirm.count(literal), 1, literal)
        for phrase in ("defaults to keep", "one confirmation", "names its other sets", "merge-gate wording arrives with"):
            self.assertIn(phrase, self.confirm)

    def test_report_keeps_the_three_cross_repository_lines(self):
        for line in ("SYNC-TODO: cross-repository text not installed",
                     "SYNC-TODO: cross-repository text incomplete (<section> not installed)",
                     "SYNC-TODO: cross-repository text incomplete (<clause> not placed)"):
            self.assertEqual(self.report.count(line), 1, line)
        self.assertIn("left in local wording", self.report)

    def test_no_folder_file_without_its_set(self):
        self.assertIn("a folder file never lands without it", self.confirm)
        self.assertIn("no member of the set absent", self.confirm)

    def test_hand_rolled_spine_keeps_its_insertions(self):   # decision 38
        body = part(self.skill, "**Spine merge gate, when a spine exists.**", "**Promotion path and status Action, every lane.**")
        for phrase in ("hand-rolled", "only on GitHub Enterprise", "for this repository", "references/contract-upgrade.md"):
            self.assertIn(phrase, body)

    def test_a_set_is_a_line_only_while_its_condition_holds(self):   # final review 3
        kinds = part(reference_text(), "## The map", "| Kind | Section |")
        for phrase in ("Condition", "a set is a manifest line only while its Condition holds",
                       "A set that is not proposed leaves no decline literal",
                       "each block it lists is then an ordinary unit under the default rule, unless another proposed set lists it"):
            self.assertIn(phrase, kinds)
        for body in (self.inventory, self.confirm, self.report, self.retrofit):
            self.assertIn("only while its Condition holds", body)

    def test_hand_rolled_spine_takes_only_the_three_insertions(self):   # final review 10
        ref = reference_text().split("## A hand-rolled Spine section")[1].split("\n## ")[0]
        body = part(self.skill, "**Spine merge gate, when a spine exists.**", "**Promotion path and status Action, every lane.**")
        merge = next(line for line in self.retrofit.splitlines() if line.startswith("- **Spine section:**"))
        for text in (ref, body):
            self.assertIn("either lane", text)
            self.assertIn("only the three insertions", text)
            self.assertIn("nothing else", text)
        self.assertIn('"A hand-rolled Spine section"', merge)
        self.assertNotIn("separately approved merge-gate wording edit", merge)

    def test_the_shared_line_arrives_with_its_set(self):   # final review 11
        self.assertIn("except the Shared line, which arrives with folder project text", self.inventory)

    def test_migration_never_moves_an_issue(self):   # final review 12
        self.assertIn("Migration never moves an issue", self.retrofit)
        self.assertIn("No issue is moved.", self.execute)

    def test_value_lines_proceed_without_the_interpreter(self):   # deferred finding 36
        self.assertIn("your own value-line rewrites, written from the contract values table, still proceed", self.inventory)

    def test_written_sections_keep_no_placeholder(self):   # Review Focus 3
        self.assertIn("a contract never keeps an unfilled placeholder", self.execute)
        self.assertIn("{{RELEASE_TRACKING}}", self.execute)
        self.assertIn("`{{EXTRA_PROJECTS}}` from Extra work projects", self.execute)

    def test_retrofit_keeps_no_contract_text_route(self):
        for gone in ("- Lifecycle text:", "- Framework bindings:", "- to-spec binding:", "- Repository property:",
                     "- PR review:", "- Status flow repair:", "**Target-repository text.**", "**Folder project text.**",
                     "**Cross-repository text.**", "**Overlapping edit sets:**", "0.6.0 or earlier", "retirement trigger"):
            self.assertNotIn(gone, self.retrofit, gone)
        for literal in CONTRACT_TEXT_LITERALS:
            self.assertNotIn(literal, self.retrofit, literal)
            if literal != CONTRACT_TEXT_LITERALS[-1]:
                self.assertEqual(reference_text().count(literal), 1, literal)
        for kept in ("- Status Action:", "- Landing order:", "- Status Action files:", "- Wayfinding closed-ness:",
                     "- Promotion path:", "branch-specific merge rule", "{{DEFAULT_BRANCH}}", "references/contract-upgrade.md"):
            self.assertIn(kept, self.retrofit, kept)


class PackagingTest(unittest.TestCase):
    def test_docs_name_the_reference_and_the_script(self):
        guide = (ROOT / "docs/guide.md").read_text()
        for name in ("`references/contract-upgrade.md`", "`scripts/contract_upgrade.py`", "`scripts/known-wordings.txt`"):
            self.assertIn(name, guide)
        self.assertIn("| `scripts/` |", (ROOT / "CONTRIBUTING.md").read_text())
        self.assertIn("test_contract_upgrade.py", (ROOT / "tests/README.md").read_text())
        prerequisites = part(guide, "## Prerequisites", "### Repository property")
        self.assertIn("`python3` 3.10 or later", prerequisites)   # final review 16

    def test_the_acceptance_list_has_scenario_41(self):
        testing = (ROOT / "tests/README.md").read_text()
        nineteen = next(line for line in testing.splitlines() if line.startswith("19. "))
        self.assertIn("references/contract-upgrade.md", nineteen)
        self.assertNotIn("framework-binding bullets", nineteen)
        self.assertIn("in a hand-rolled Spine section offers only the insertions", nineteen)
        last = next(line for line in testing.splitlines() if line.startswith("41. "))
        for phrase in ("record-wordings", "one", "nothing else", "current before the change"):
            self.assertIn(phrase, last)

    def test_the_clause_list_points_at_the_map(self):
        body = (ROOT / "references/cross-repo.md").read_text().split("## The edit set's clauses")[1]
        opening = body.split("\n| # |")[0]
        self.assertIn("references/contract-upgrade.md", opening)
        self.assertNotIn("references/migrate-retrofit.md", opening)
        self.assertIn("left in local wording", opening)
        for line in ("SYNC-TODO: cross-repository text not installed",
                     "SYNC-TODO: cross-repository text incomplete (<section> not installed)",
                     "SYNC-TODO: cross-repository text incomplete (<clause> not placed)"):
            self.assertIn(line, opening)

    def test_earlier_specs_are_annotated_not_rewritten(self):
        for path in ("docs/specs/2026-12-05-cross-repo-parents-and-home-sweep-design.md",
                     "docs/specs/2026-11-28-target-repo-and-folder-projects-design.md"):
            status = next(l for l in (ROOT / path).read_text().splitlines() if l.startswith(("**Status:**", "Status:")))
            self.assertIn("2026-12-08-contract-upgrade-map-design.md", status, path)

    def test_no_dashes_in_new_files(self):
        for path in ("references/contract-upgrade.md", "scripts/contract_upgrade.py", "tests/test_contract_upgrade.py"):
            text = (ROOT / path).read_text()
            self.assertNotIn(chr(0x2014), text, path)
            self.assertNotIn(chr(0x2013), text, path)


if __name__ == "__main__":
    unittest.main()
